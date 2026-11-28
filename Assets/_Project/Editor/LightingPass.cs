using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using DryRun.Heist;
using DryRun.Level;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using static DryRun.EditorTools.LevelKit;
using Debug = UnityEngine.Debug;
using Object = UnityEngine.Object;

namespace DryRun.EditorTools
{
    // M6.04 lighting (ART_BIBLE 5 and 6, TDD 8e). Apply runs on the final geometry after ArtPass: the night and day
    // practicals, the door frames with their stops, the shadow seals at every junction, the probe volume, one reflection
    // probe per room, the post volume and the reference views; then the leak audit. AfterSave bakes the adaptive probe
    // volumes for the Day and Night scenarios and each room's reflection probe per scenario.
    public static class LightingPass
    {
        public const string Folder = Root + "/Lighting";
        public const string Generated = Folder + "/Generated";          // bake output and fitting materials, not committed
        public const string DayProfilePath = Folder + "/Profiles/VP_Day.asset";
        public const string NightProfilePath = Folder + "/Profiles/VP_Night.asset";
        public const string ConeShaderPath = Folder + "/Shaders/BeamCone.shader";
        const string BakingSetPath = Generated + "/Jeweller APV.asset";
        const string LightingSettingsPath = Generated + "/Jeweller.lighting";

        public const float StopDepth = 0.03f, StopOverlap = 0.015f, LeafGap = 0.02f;
        public const float SealOverlap = 0.02f, RoomMargin = 0.1f;

        static readonly string[] OutsideAreas = { "Street", "Side Passage", "Alley", "Roof", "Light Well" };
        static readonly string[] DarkByDay = { "Stockroom", "Strong Room", "Basement Stairs", "Storage", "Utility" };
        static readonly string[] FrontOfHouse = { "Showroom", "Consultation" };
        static readonly string[] StructureGroups = { "Ground", "Basement", "Ceilings", "Roof", "Outside" };

        // Reference views (ART_BIBLE 5.1, TDD 8e.8): the eye and, outside, the yaw; rooms face their centre.
        static readonly (string name, Vector3 eye, float yaw)[] StandTable =
        {
            ("Showroom", V(5f, 1.65f, 0.6f), float.NaN),
            ("Consultation", V(2.9f, 1.65f, 9.1f), float.NaN),
            ("Office", V(3.0f, 1.65f, 10.0f), float.NaN),
            ("Staff Room", V(3.1f, 1.65f, 13.6f), float.NaN),
            ("Corridor", V(4.4f, 1.65f, 7.4f), float.NaN),
            ("Workshop", V(5.7f, 1.65f, 7.4f), float.NaN),
            ("Stairwell", V(6.0f, 1.65f, 13.6f), float.NaN),
            ("Stockroom", V(9.6f, 1.65f, 9.8f), float.NaN),
            ("Strong Room", V(7.6f, 1.65f, 11.8f), float.NaN),
            ("Basement Stairs", V(6.0f, -0.95f, 9.8f), float.NaN),
            ("Storage", V(9.5f, -0.95f, 9.0f), float.NaN),
            ("Utility", V(7.2f, -0.95f, 10.0f), float.NaN),
            ("Street", V(5f, 1.65f, -6.5f), 0f),
            ("Side Passage", V(10.8f, 1.65f, 1.0f), 0f),
            ("Alley", V(13.5f, 1.65f, 17f), -100f),
            ("Roof", V(5f, 4.85f, 3f), 0f),
        };

        // Intensities (URP units), tuned against ART_BIBLE 5.1 with the exposure test.
        public static float NightFill = 0.6f, DayDarkFill = 0.4f;
        public static float StreetLamp = 12f, StreetLampMiddle = 45f, AlleyFlood = 12f, SecurityDownlight = 8f;
        public static float ExitSignLight = 0.4f, DisplayStrip = 0.6f, IslandStrip = 1.2f;

        public static void Apply(Transform level, List<string> problems)
        {
            Directory.CreateDirectory(Generated);
            Transform group = level.Find("Lighting");
            PhaseLighting phase = group.GetComponent<PhaseLighting>();
            var day = new List<Light>(phase.dayOnly);
            var night = new List<Light>(phase.nightOnly);
            Fittings fit = Fittings.Load();

            Transform nightGroup = Group("Night", group);
            Transform dayGroup = Group("Day", group);
            Transform baked = Group("Baked", group);

            BuildStreet(nightGroup, night, fit);
            BuildInteriorNight(nightGroup, night, fit);
            BuildEvents(level, nightGroup, fit);
            BuildDayFittings(level, dayGroup, day, fit);
            BuildFills(level, Group("Night", baked), Group("Day", baked));
            BuildCones(level, fit);
            BuildFrames(level, Group("Door Frames", group));
            BuildSeals(level, Group("Seals", group));
            BuildProbes(level, group, phase);
            BuildVolume(group, phase);
            BuildStandPoints(level, group);

            phase.dayOnly = day.ToArray();
            phase.nightOnly = night.ToArray();
            foreach (MeshRenderer renderer in level.GetComponentsInChildren<MeshRenderer>(true))
                renderer.receiveGI = ReceiveGI.LightProbes;

            problems.AddRange(LeakAudit(level));
        }

        // ---- Night ----

        static void BuildStreet(Transform parent, List<Light> night, Fittings fit)
        {
            for (int i = 0; i < 3; i++)
            {
                float x = -3f + i * 8f;
                bool middle = i == 1;
                Vector3 at = V(x, 5f, -7.2f);
                Box("Lamp Post", parent, V(x - 0.06f, 0f, -7.45f), V(x + 0.06f, 5.1f, -7.33f), fit.housing, false);
                Box("Lamp Arm", parent, V(x - 0.05f, 5.1f, -7.45f), V(x + 0.05f, 5.16f, -7.05f), fit.housing, false);
                Emitter("Lamp Head", parent, V(x - 0.15f, 5.04f, -7.35f), V(x + 0.15f, 5.1f, -7.05f), fit.warm);
                Quaternion aim = middle ? Quaternion.LookRotation(V(5f, 0.8f, -0.3f) - at) : Quaternion.Euler(90f, 0f, 0f);
                night.Add(Spot("Street Lamp " + (i + 1), parent, at, aim, 70f, middle ? 14f : 10f,
                    middle ? StreetLampMiddle : StreetLamp, Hex("#FFC58A"), middle ? LightShadows.Soft : LightShadows.None, LightmapBakeType.Mixed));
            }

            Box("Flood Housing", parent, V(4.25f, 3.42f, 14.1f), V(4.55f, 3.6f, 14.32f), fit.housing, false);
            night.Add(Spot("Alley Flood", parent, V(4.4f, 3.4f, 14.3f), Quaternion.Euler(47f, 0f, 0f), 90f, 9f, AlleyFlood, Hex("#CFE0FF"),
                LightShadows.None, LightmapBakeType.Mixed));
        }

        static void BuildInteriorNight(Transform parent, List<Light> night, Fittings fit)
        {
            // The one showroom light left on for passing patrols, over the display island.
            Light security = Spot("Security Downlight", parent, V(5f, 2.92f, 3.4f), Quaternion.Euler(90f, 0f, 0f), 50f, 6f,
                SecurityDownlight, Hex("#FFE6C2"), LightShadows.Soft, LightmapBakeType.Mixed);
            night.Add(security);
            GameObject disc = Emitter("Security Downlight Fitting", parent, V(4.88f, 2.96f, 3.28f), V(5.12f, 3f, 3.52f), fit.warm);
            AddPractical(disc, Practical.Kind.Mains, fit.warm, fit.dark, new[] { security }, new[] { disc.GetComponent<Renderer>() }, false, true);

            // Exit signs: battery-backed, over the front door, the back door (corridor side) and the stair door.
            ExitSign("Exit Sign Front", parent, V(4.75f, 2.25f, 0.1f), V(5.25f, 2.4f, 0.13f), V(5f, 2.32f, 0.55f), fit);
            ExitSign("Exit Sign Back", parent, V(4.15f, 2.25f, 13.87f), V(4.65f, 2.4f, 13.9f), V(4.4f, 2.32f, 13.45f), fit);
            ExitSign("Exit Sign Stair", parent, V(5.17f, 2.25f, 13.05f), V(5.2f, 2.4f, 13.55f), V(4.75f, 2.32f, 13.3f), fit);

            // Standby LEDs (emissive only): kettle, monitor, the alarm panel, the keypad.
            Led("Standby LED Kettle", parent, V(2.3f, 0.9f, 12.38f), V(2.34f, 0.92f, 12.42f), Practical.Kind.Standby, fit.red, fit);
            Led("Standby LED Monitor", parent, V(0.6f, 0.75f, 10.62f), V(0.64f, 0.77f, 10.66f), Practical.Kind.Standby, fit.red, fit);
            Led("Panel LED", parent, V(9.714f, -1.21f, 12.09f), V(9.72f, -1.19f, 12.11f), Practical.Kind.PanelLed, fit.red, fit);
            // In the keypad model's LED bezel, where the door refit measured it (Art/Export/level_door_refit.json).
            Vector3 k = SecurityPass.KeypadCentre;
            Bounds keypadLed = new Bounds();
            if (!DoorRefit.Device("Keypad LED", out keypadLed)) keypadLed.SetMinMax(k + V(0.04f, 0.05f, -0.026f), k + V(0.06f, 0.07f, -0.02f));
            Led("Keypad LED", parent, keypadLed.min, keypadLed.max, Practical.Kind.KeypadLed, fit.amber, fit);
        }

        // The loud alarm's bell box strobe on the fascia and the stage 1 patrol car's light bar.
        static void BuildEvents(Transform level, Transform parent, Fittings fit)
        {
            // On the batch 06 fascia's bell box panel (its BellBox_Mount): 50 mm south of the brick face, in front of the
            // 50 mm board (z -0.15..-0.1).
            Box("Bell Box", parent, V(8.3f, 2.65f, -0.25f), V(8.7f, 3.0f, -0.15f), fit.housing, false);
            GameObject lens = Emitter("Bell Box Strobe", parent, V(8.42f, 2.6f, -0.23f), V(8.58f, 2.65f, -0.16f), fit.dark);
            Light strobe = Spot("Alarm Strobe", parent, V(8.5f, 2.62f, -0.45f), Quaternion.Euler(20f, 180f, 0f), 150f, 4f, 6f,
                Hex("#FF6A00"), LightShadows.None, LightmapBakeType.Realtime);
            strobe.enabled = false;
            AddPractical(lens, Practical.Kind.Strobe, fit.orange, fit.dark, new[] { strobe }, new[] { lens.GetComponent<Renderer>() }, true, true);

            Vector3 car = V(8.5f, 0f, -4.3f);
            Transform stand = level.Find("Police/Cars/Stage 1 Patrol Car");
            if (stand != null) car = stand.position;
            var bar = new GameObject("Police Light Bar").transform;
            bar.SetParent(parent, false);
            bar.position = car + V(0f, 1.6f, 0f);
            var lights = new Light[2];
            for (int i = 0; i < 2; i++)
            {
                lights[i] = Spot("Police Light " + (i == 0 ? "Left" : "Right"), bar, car + V(i == 0 ? -0.35f : 0.35f, 1.6f, 0f),
                    Quaternion.Euler(6f, i == 0 ? -12f : 12f, 0f), 100f, 13f, 10f, Hex("#2E6BFF"), LightShadows.Hard, LightmapBakeType.Realtime);
                lights[i].shadowResolution = LightShadowResolution.Low;
                lights[i].enabled = false;
            }

            AddPractical(bar.gameObject, Practical.Kind.PoliceBar, null, null, lights, new Renderer[0], true, true);
        }
        // ---- Day ----

        static void BuildDayFittings(Transform level, Transform parent, List<Light> day, Fittings fit)
        {
            // Downlight and batten fittings over the day lights the builder placed (JewellerBuilder.DayLights).
            foreach (Light light in level.Find("Lighting").GetComponentsInChildren<Light>(true))
            {
                if (!light.name.StartsWith("Day Light ")) continue;
                Vector3 p = light.transform.position;
                bool spot = light.name.StartsWith("Day Light Showroom");
                GameObject fitting = spot
                    ? Emitter(light.name + " Fitting", parent, V(p.x - 0.09f, 2.96f, p.z - 0.09f), V(p.x + 0.09f, 3f, p.z + 0.09f), fit.warm)
                    : Emitter(light.name + " Batten", parent, V(p.x - 0.06f, 2.94f, p.z - 0.6f), V(p.x + 0.06f, 3f, p.z + 0.6f), fit.cool);
                Light[] driven = light.lightmapBakeType == LightmapBakeType.Baked ? new Light[0] : new[] { light };
                AddPractical(fitting, Practical.Kind.Mains, spot ? fit.warm : fit.cool, fit.dark, driven, new[] { fitting.GetComponent<Renderer>() }, true, false);
            }

            // Display case strips: an emissive strip under each window display's pelmet and along the island, each with
            // one contained point light.
            foreach (var d in SecurityPass.Displays)
            {
                GameObject strip = Emitter("Display Strip " + d.name, parent, V(d.x0 + 0.1f, SecurityPass.HousingBottom - 0.02f, 0.25f),
                    V(d.x1 - 0.1f, SecurityPass.HousingBottom, 0.29f), fit.display);
                Light light = Point("Display Light " + d.name, parent, V((d.x0 + d.x1) * 0.5f, 1.75f, 0.5f), 0.55f, DisplayStrip, Hex("#FFF6E8"));
                light.enabled = false;
                day.Add(light);
                AddPractical(strip, Practical.Kind.Mains, fit.display, fit.dark, new[] { light }, new[] { strip.GetComponent<Renderer>() }, true, false);
            }

            // In the LED profile under the south top rail of SM_Case_Island_A (batch 01 metrics, integration point 3).
            GameObject island = Emitter("Display Strip Island", parent, V(4.03f, 1.255f, 2.822f), V(5.97f, 1.27f, 2.836f), fit.display);
            Light islandLight = Point("Display Light Island", parent, V(5f, 1.5f, 3.4f), 1.2f, IslandStrip, Hex("#FFF6E8"));
            islandLight.enabled = false;
            day.Add(islandLight);
            AddPractical(island, Practical.Kind.Mains, fit.display, fit.dark, new[] { islandLight }, new[] { island.GetComponent<Renderer>() }, true, false);
        }
        // Baked-only fill: the probes carry it, nothing renders it in real time. At night it lifts every room off black
        // (ART_BIBLE 5.1: no view below 0.02) and stands in for the night sky and the moon outside; by day it lifts the
        // rooms whose lights stay off and the overcast sky in the shade outside. Strength per place (scaled by floor
        // area inside), tuned against ART_BIBLE 5.1.
        public static readonly Dictionary<string, (float night, float day)> FillTable = new Dictionary<string, (float, float)>
        {
            { "Showroom", (0.8f, 0f) }, { "Consultation", (0.75f, 0f) }, { "Office", (0.42f, 0f) }, { "Staff Room", (0.6f, 0f) },
            { "Corridor", (0.9f, 0f) }, { "Workshop", (1.0f, 0f) }, { "Stairwell", (0.6f, 0f) }, { "Stockroom", (0.55f, 1.2f) },
            { "Strong Room", (0.8f, 1.2f) }, { "Basement Stairs", (0.06f, 0.13f) }, { "Storage", (1.25f, 2.5f) }, { "Utility", (0.85f, 1.7f) },
        };

        // Outside: the strength of a place is shared by `count` fills spaced evenly from `from` to `to`, so a long, narrow
        // passage is lit along its length instead of from one hot spot between its walls.
        static readonly (string name, Vector3 from, Vector3 to, int count, float range, float night, float day)[] OutsideFills =
        {
            ("Street", V(5f, 2.8f, -4f), V(5f, 2.8f, -4f), 1, 14f, 3f, 0.3f),
            ("Side Passage", V(10.8f, 4f, 1.5f), V(10.8f, 4f, 12.5f), 3, 8f, 23f, 11f),
            ("Alley", V(-2f, 4f, 16.2f), V(14f, 4f, 16.2f), 3, 10f, 46f, 17f),
            ("Roof", V(5f, 6.5f, 7f), V(5f, 6.5f, 7f), 1, 10f, 60f, 5f),
        };

        public static float OutsideNightFill = 4f, OutsideDayFill = 16f;

        static void BuildFills(Transform level, Transform night, Transform day)
        {
            foreach (RoomVolume room in level.GetComponentsInChildren<RoomVolume>(true))
            {
                if (Array.IndexOf(OutsideAreas, room.roomName) >= 0 || !FillTable.TryGetValue(room.roomName, out var strength)) continue;
                Bounds box = RoomBox(room);
                // The basement flight fills the middle of its shaft: that fill hangs over the foot of the stairs instead.
                Vector3 centre = V(box.center.x, box.min.y + 1.6f, room.roomName == "Basement Stairs" ? box.min.z + 0.9f : box.center.z);
                float range = Mathf.Max(box.size.x, box.size.z) * 0.9f + 1.5f;
                float area = Mathf.Max(1f, box.size.x * box.size.z / 8.75f);
                if (strength.night > 0f) Fill("Fill " + room.roomName, night, centre, range, NightFill * area * strength.night, Hex("#8FA3CF"));
                if (strength.day > 0f) Fill("Fill " + room.roomName, day, centre, range, DayDarkFill * area * strength.day, Hex("#E8E4DC"));
            }

            foreach (var row in OutsideFills)
            {
                for (int i = 0; i < row.count; i++)
                {
                    Vector3 at = row.count == 1 ? row.from : Vector3.Lerp(row.from, row.to, i / (row.count - 1f));
                    string name = "Sky " + row.name + (row.count == 1 ? "" : " " + (i + 1));
                    Fill(name, night, at, row.range, OutsideNightFill * row.night / row.count, Hex("#6E86B8"));
                    if (row.day > 0f) Fill(name, day, at, row.range, OutsideDayFill * row.day / row.count, Hex("#DDE3EA"));
                }
            }
        }

        static void Fill(string name, Transform parent, Vector3 at, float range, float intensity, Color colour)
        {
            Light light = Point(name, parent, at, range, intensity, colour);
            light.lightmapBakeType = LightmapBakeType.Baked;
            light.shadows = LightShadows.Soft;
            light.enabled = false;
        }
        static void BuildCones(Transform level, Fittings fit)
        {
            // Beams and torches move: real time only, never baked into the probes where they stood at build time.
            foreach (SecurityCamera camera in level.GetComponentsInChildren<SecurityCamera>(true))
            {
                if (camera.beam == null) continue;
                camera.beam.lightmapBakeType = LightmapBakeType.Realtime;
                camera.beam.gameObject.AddComponent<BeamCone>().template = fit.cone;
            }

            foreach (Guard guard in level.GetComponentsInChildren<Guard>(true))
            {
                Light torch = guard.eye != null ? guard.eye.GetComponent<Light>() : null;
                if (torch == null) continue;
                torch.lightmapBakeType = LightmapBakeType.Realtime;
                torch.gameObject.AddComponent<BeamCone>().template = fit.cone;
            }
        }

        // ---- Light seal ----

        // A stop on both jambs and the head of every doorway door, on one face of the leaf: 30 mm deep, overlapping the
        // closed leaf edge by 15 mm across the 20 mm gap (ART_BIBLE 5.4, 7). No collider: the clear opening, the leaf and
        // everything the player or an agent meets stay as they are.
        static void BuildFrames(Transform level, Transform parent)
        {
            Material material = Mat("Door", new Color(0.85f, 0.52f, 0.2f));
            foreach (Door door in level.Find("Doors").GetComponentsInChildren<Door>(true))
            {
                Transform frame = Group(door.name, parent);
                // A door of the refit: the stops the frame model renders, hinge stop from the hinge jamb, latch stop to the
                // latch jamb (Art/Export/level_door_refit.json), still overlapping the leaf edges by 15 mm.
                DoorRefit.Entry refit = DoorRefit.Of(door.name);
                if (refit != null && refit.stops.Count == 3)
                {
                    foreach (var stop in refit.stops)
                        StopBox(stop.Key, frame, door.transform, stop.Value.min, stop.Value.max, material);
                    continue;
                }

                Bounds leaf = LeafLocal(door);
                float x0 = leaf.min.x, x1 = leaf.max.x, y0 = leaf.min.y, y1 = leaf.max.y, z = leaf.max.z;
                float head = y1 + LeafGap;
                StopBox("Stop Hinge", frame, door.transform, V(x0 - LeafGap, y0 - 0.01f, z), V(x0 + StopOverlap, head, z + StopDepth), material);
                StopBox("Stop Latch", frame, door.transform, V(x1 - StopOverlap, y0 - 0.01f, z), V(x1 + LeafGap, head, z + StopDepth), material);
                StopBox("Stop Head", frame, door.transform, V(x0 - LeafGap, y1 - StopOverlap, z), V(x1 + LeafGap, head, z + StopDepth), material);
            }
        }

        // The closed leaf in the door's own space.
        public static Bounds LeafLocal(Door door)
        {
            Transform leaf = door.leaf.transform;
            Vector3 centre = door.transform.InverseTransformPoint(leaf.position);
            Vector3 size = Quaternion.Inverse(door.transform.rotation) * leaf.rotation * leaf.lossyScale;
            return new Bounds(centre, V(Mathf.Abs(size.x), Mathf.Abs(size.y), Mathf.Abs(size.z)));
        }

        static void StopBox(string name, Transform parent, Transform space, Vector3 min, Vector3 max, Material material)
        {
            Vector3 a = space.TransformPoint(min), b = space.TransformPoint(max);
            Box(name, parent, Vector3.Min(a, b), Vector3.Max(a, b), material, false);
        }
        // A shadow-only twin of every wall, post, lintel, sill and slab, grown 20 mm past each in-plane edge, so every
        // junction overlaps by at least 20 mm in the shadow maps and in the bake (ART_BIBLE 5.4). No collider.
        public static bool Seals = true;

        static void BuildSeals(Transform level, Transform parent)
        {
            if (!Seals) return;
            Mesh cube = CubeMesh();
            foreach (BoxCollider piece in Structure(level))
            {
                Bounds grown = SealBounds(piece.bounds);
                var seal = new GameObject("Seal " + piece.name) { isStatic = true };
                seal.transform.SetParent(parent, false);
                seal.transform.position = grown.center;
                seal.transform.localScale = grown.size;
                seal.AddComponent<MeshFilter>().sharedMesh = cube;
                var renderer = seal.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = piece.GetComponent<MeshRenderer>().sharedMaterial;
                renderer.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
                renderer.receiveShadows = false;
            }
        }

        static Mesh cubeMesh;

        static Mesh CubeMesh()
        {
            if (cubeMesh == null)
            {
                GameObject primitive = GameObject.CreatePrimitive(PrimitiveType.Cube);
                cubeMesh = primitive.GetComponent<MeshFilter>().sharedMesh;
                Object.DestroyImmediate(primitive);
            }

            return cubeMesh;
        }

        public static Bounds SealBounds(Bounds b)
        {
            Vector3 size = b.size;
            int thin = size.x <= size.y && size.x <= size.z ? 0 : size.y <= size.z ? 1 : 2;
            for (int axis = 0; axis < 3; axis++)
                if (axis != thin) size[axis] += 2f * SealOverlap;
            return new Bounds(b.center, size);
        }

        // Walls, posts, lintels, sills, slabs, parapets and the outside walls: the direct children of the structure
        // groups with a box collider and a shadow-casting renderer.
        static List<BoxCollider> Structure(Transform level)
        {
            var found = new List<BoxCollider>();
            foreach (string name in StructureGroups)
            {
                Transform group = level.Find(name);
                if (group == null) continue;
                foreach (Transform child in group)
                {
                    var box = child.GetComponent<BoxCollider>();
                    var renderer = child.GetComponent<MeshRenderer>();
                    if (box == null || renderer == null || renderer.shadowCastingMode != ShadowCastingMode.On) continue;
                    found.Add(box);
                }
            }

            return found;
        }

        // ---- Probes, post, stand points ----

        static void BuildProbes(Transform level, Transform group, PhaseLighting phase)
        {
            var volume = new GameObject("Probe Volume").AddComponent<ProbeVolume>();
            volume.transform.SetParent(group, false);
            volume.mode = ProbeVolume.Mode.Global;

            // Inside the building every room gets the finest probe spacing (0.5 m), empty space included: a large room
            // left to the coarse bricks interpolates between its walls and the street.
            var interior = new GameObject("Probe Volume Interior").AddComponent<ProbeVolume>();
            interior.transform.SetParent(group, false);
            interior.transform.position = V(5f, 0.2f, 7f);
            interior.mode = ProbeVolume.Mode.Local;
            interior.size = V(10.4f, 6.2f, 14.4f);
            interior.fillEmptySpaces = true;
            interior.overridesSubdivLevels = true;
            interior.lowestSubdivLevelOverride = 0;
            interior.highestSubdivLevelOverride = 0;

            Transform parent = Group("Reflection Probes", group);
            var probes = new List<ReflectionProbe>();
            foreach (RoomVolume room in level.GetComponentsInChildren<RoomVolume>(true))
            {
                if (Array.IndexOf(OutsideAreas, room.roomName) >= 0) continue;
                Bounds box = RoomBox(room);
                var probe = new GameObject("Reflection " + room.roomName).AddComponent<ReflectionProbe>();
                probe.transform.SetParent(parent, false);
                probe.transform.position = V(box.center.x, box.min.y + 1.6f, box.center.z);
                probe.mode = ReflectionProbeMode.Custom;
                probe.boxProjection = true;
                probe.size = box.size - V(0.2f, 0f, 0.2f);
                probe.center = box.center - probe.transform.position;
                probe.resolution = 128;
                probe.blendDistance = 0.2f;
                probe.hdr = true;
                probe.importance = 2;
                probes.Add(probe);
            }

            // Outside, one probe over the roof for the street, the passages and the roof: without it they reflect the
            // default environment, which is neither the day nor the night sky.
            var outside = new GameObject("Reflection Outside").AddComponent<ReflectionProbe>();
            outside.transform.SetParent(parent, false);
            outside.transform.position = V(5f, 4.85f, 7f);
            outside.mode = ReflectionProbeMode.Custom;
            outside.boxProjection = false;
            outside.size = V(44f, 16f, 46f);
            outside.center = V(0f, -1.85f, 0f);
            outside.resolution = 128;
            outside.blendDistance = 1f;
            outside.hdr = true;
            outside.importance = 1;
            probes.Add(outside);

            phase.reflectionProbes = probes.ToArray();
        }

        static void BuildVolume(Transform group, PhaseLighting phase)
        {
            var volume = new GameObject("Post Volume").AddComponent<Volume>();
            volume.transform.SetParent(group, false);
            volume.isGlobal = true;
            volume.priority = 10f;
            phase.dayProfile = Profile(DayProfilePath, false);
            phase.nightProfile = Profile(NightProfilePath, true);
            phase.volume = volume;
            volume.sharedProfile = phase.nightProfile;
        }
        static void BuildStandPoints(Transform level, Transform group)
        {
            var rooms = new Dictionary<string, RoomVolume>();
            foreach (RoomVolume room in level.GetComponentsInChildren<RoomVolume>(true)) rooms[room.roomName] = room;
            var points = new List<StandPoints.Point>();
            foreach (var row in StandTable)
            {
                float yaw = row.yaw;
                if (float.IsNaN(yaw))
                {
                    Vector3 to = rooms[row.name].bounds.center - row.eye;
                    yaw = Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg;
                }

                bool outside = Array.IndexOf(OutsideAreas, row.name) >= 0;
                points.Add(new StandPoints.Point
                {
                    name = row.name,
                    place = outside ? "street" : Array.IndexOf(FrontOfHouse, row.name) >= 0 ? "showroom" : "back",
                    litByDay = Array.IndexOf(DarkByDay, row.name) < 0,
                    eye = row.eye,
                    yaw = yaw,
                    pitch = outside ? 12f : 0f,
                });
            }

            group.gameObject.AddComponent<StandPoints>().points = points.ToArray();
        }

        // ---- Post profiles (ART_BIBLE 6; the final values are recorded there) ----

        public struct Post
        {
            public float exposure, contrast, saturation, temperature, tint;
            public float bloomThreshold, bloomIntensity, bloomScatter, vignette, vignetteSmoothness, grain;
        }

        public static Post DayPost = new Post
        {
            exposure = 0f, contrast = 8f, saturation = -5f, temperature = 0f, tint = 0f,
            bloomThreshold = 1.1f, bloomIntensity = 0.15f, bloomScatter = 0.6f, vignette = 0.18f, vignetteSmoothness = 0.4f, grain = 0.05f,
        };

        public static Post NightPost = new Post
        {
            exposure = 2.0f, contrast = 12f, saturation = -18f, temperature = -12f, tint = 2f,
            bloomThreshold = 0.9f, bloomIntensity = 0.3f, bloomScatter = 0.65f, vignette = 0.28f, vignetteSmoothness = 0.45f, grain = 0.14f,
        };

        static VolumeProfile Profile(string path, bool night)
        {
            Post v = night ? NightPost : DayPost;
            Directory.CreateDirectory(System.IO.Path.GetDirectoryName(path));
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if (profile == null)
            {
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, path);
            }

            Get<Tonemapping>(profile).mode.Override(TonemappingMode.ACES);
            var colour = Get<ColorAdjustments>(profile);
            colour.postExposure.Override(v.exposure);
            colour.contrast.Override(v.contrast);
            colour.saturation.Override(v.saturation);
            var balance = Get<WhiteBalance>(profile);
            balance.temperature.Override(v.temperature);
            balance.tint.Override(v.tint);
            var smh = Get<ShadowsMidtonesHighlights>(profile);
            smh.shadows.Override(night ? new Vector4(0.847f, 0.894f, 1f, 0f) : new Vector4(1f, 1f, 1f, 0f));
            smh.midtones.Override(new Vector4(1f, 1f, 1f, 0f));
            smh.highlights.Override(night ? new Vector4(1f, 0.945f, 0.878f, 0f) : new Vector4(1f, 1f, 1f, 0f));
            var bloom = Get<Bloom>(profile);
            bloom.threshold.Override(v.bloomThreshold);
            bloom.intensity.Override(v.bloomIntensity);
            bloom.scatter.Override(v.bloomScatter);
            var vignette = Get<Vignette>(profile);
            vignette.intensity.Override(v.vignette);
            vignette.smoothness.Override(v.vignetteSmoothness);
            var grain = Get<FilmGrain>(profile);
            grain.type.Override(FilmGrainLookup.Thin1);
            grain.intensity.Override(v.grain);
            Get<MotionBlur>(profile).intensity.Override(0f);
            Get<DepthOfField>(profile).mode.Override(DepthOfFieldMode.Off);
            Get<ChromaticAberration>(profile).intensity.Override(0f);
            Get<LensDistortion>(profile).intensity.Override(0f);
            Get<PaniniProjection>(profile).distance.Override(0f);

            foreach (VolumeComponent component in profile.components) EditorUtility.SetDirty(component);
            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            return profile;
        }

        static T Get<T>(VolumeProfile profile) where T : VolumeComponent
        {
            if (profile.TryGet(out T component)) return component;
            component = profile.Add<T>(false);
            component.name = typeof(T).Name;
            component.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy;
            AssetDatabase.AddObjectToAsset(component, profile);
            return component;
        }
        // ---- Leak audit (ART_BIBLE 5.4) ----

        // The level's problems against the leak rules: an unshadowed real-time light whose lit volume leaves its room
        // (plus 0.1 m) or, outside, enters the building; a doorway door without its three stops; a structure piece without
        // its 20 mm shadow seal. Empty: no leak by the rules. Works on the edit-mode level and in play mode.
        public static List<string> LeakAudit(Transform level)
        {
            var problems = new List<string>();
            var rooms = new List<(string name, Bounds box, bool outside)>();
            foreach (RoomVolume room in level.GetComponentsInChildren<RoomVolume>(true))
            {
                bool outside = Array.IndexOf(OutsideAreas, room.roomName) >= 0;
                rooms.Add((room.roomName, outside ? room.bounds : RoomBox(room), outside));
            }

            foreach (Light light in Object.FindObjectsByType<Light>(FindObjectsInactive.Include))
            {
                if (light.gameObject.scene != level.gameObject.scene) continue;
                if (light.shadows != LightShadows.None || IsBaked(light)) continue;
                if (light.type == LightType.Directional)
                {
                    problems.Add($"Leak: {PathOf(light.transform)} is a directional light without shadows");
                    continue;
                }

                Vector3 at = light.transform.position;
                int home = -1;
                for (int i = 0; i < rooms.Count && home < 0; i++)
                    if (!rooms[i].outside && rooms[i].box.Contains(at)) home = i;

                foreach (Vector3 p in LitSamples(light))
                {
                    string leak = null;
                    if (home >= 0)
                    {
                        Bounds allowed = rooms[home].box;
                        allowed.Expand(2f * RoomMargin);
                        if (!allowed.Contains(p)) leak = $"outside {rooms[home].name} plus {RoomMargin} m";
                    }
                    else
                        foreach (var room in rooms)
                        {
                            if (room.outside) continue;
                            Bounds inner = room.box;
                            inner.Expand(-2f * RoomMargin);
                            if (inner.Contains(p)) { leak = "inside " + room.name; break; }
                        }

                    if (leak == null) continue;
                    problems.Add($"Leak: {PathOf(light.transform)} has no shadows and reaches {p.ToString("F2")}, {leak}");
                    break;
                }
            }

            Transform doors = level.Find("Doors");
            Transform frames = level.Find("Lighting/Door Frames");
            if (doors != null)
                foreach (Door door in doors.GetComponentsInChildren<Door>(true))
                {
                    string missing = FrameProblem(door, frames != null ? frames.Find(door.name) : null);
                    if (missing != null) problems.Add($"Leak: {door.name}: {missing}");
                }

            Transform seals = level.Find("Lighting/Seals");
            if (!Seals) seals = null;
            var sealBounds = new List<Bounds>();
            if (seals != null)
                foreach (MeshRenderer seal in seals.GetComponentsInChildren<MeshRenderer>(true))
                    if (seal.shadowCastingMode != ShadowCastingMode.Off) sealBounds.Add(seal.bounds);
            foreach (BoxCollider piece in Seals ? Structure(level) : new List<BoxCollider>())
            {
                Bounds need = SealBounds(piece.bounds);
                need.Expand(-0.002f);
                bool covered = false;
                foreach (Bounds b in sealBounds)
                    if (b.Contains(need.min) && b.Contains(need.max)) { covered = true; break; }
                if (!covered) problems.Add($"Leak: {PathOf(piece.transform)} has no shadow seal overlapping its junctions by {SealOverlap * 1000f:0} mm");
            }

            return problems;
        }

        static bool IsBaked(Light light) => light.lightmapBakeType == LightmapBakeType.Baked;

        // A door's frame: three stops against the same face of the closed leaf, each overlapping its edge by 15 mm or more.
        public static string FrameProblem(Door door, Transform frame)
        {
            if (frame == null) return "no frame";
            Bounds leaf = LeafLocal(door);
            foreach (string stop in new[] { "Stop Hinge", "Stop Latch", "Stop Head" })
            {
                Transform piece = frame.Find(stop);
                MeshRenderer renderer = piece != null ? piece.GetComponent<MeshRenderer>() : null;
                if (renderer == null || renderer.shadowCastingMode == ShadowCastingMode.Off) return "no " + stop.ToLowerInvariant();
                Bounds s = ToLocal(door.transform, renderer.bounds);
                bool againstFace = Mathf.Abs(s.min.z - leaf.max.z) < 0.002f || Mathf.Abs(s.max.z - leaf.min.z) < 0.002f;
                float overlap = stop == "Stop Head"
                    ? Mathf.Min(s.max.y, leaf.max.y) - Mathf.Max(s.min.y, leaf.min.y)
                    : Mathf.Min(s.max.x, leaf.max.x) - Mathf.Max(s.min.x, leaf.min.x);
                if (!againstFace || overlap < StopOverlap - 0.0005f)
                    return $"{stop.ToLowerInvariant()} overlaps the leaf by {overlap * 1000f:0} mm";
            }

            return null;
        }

        static Bounds ToLocal(Transform space, Bounds world)
        {
            Vector3 a = space.InverseTransformPoint(world.min), b = space.InverseTransformPoint(world.max);
            var local = new Bounds();
            local.SetMinMax(Vector3.Min(a, b), Vector3.Max(a, b));
            return local;
        }

        // Points on the boundary of what a light reaches: the range sphere of a point light; the apex and a grid of
        // directions inside the cone at full range for a spot.
        static IEnumerable<Vector3> LitSamples(Light light)
        {
            Vector3 at = light.transform.position;
            if (light.type == LightType.Point)
            {
                for (int x = -1; x <= 1; x++)
                for (int y = -1; y <= 1; y++)
                for (int z = -1; z <= 1; z++)
                    if (x != 0 || y != 0 || z != 0) yield return at + V(x, y, z).normalized * light.range;
                yield break;
            }

            if (light.type != LightType.Spot) yield break;
            yield return at;
            Quaternion rotation = light.transform.rotation;
            float half = light.spotAngle * 0.5f;
            for (int ring = 0; ring <= 6; ring++)
            {
                float polar = half * ring / 6f;
                int steps = ring == 0 ? 1 : 24;
                for (int i = 0; i < steps; i++)
                {
                    Vector3 direction = Quaternion.AngleAxis(i * 360f / steps, Vector3.forward) * (Quaternion.AngleAxis(polar, Vector3.right) * Vector3.forward);
                    yield return at + rotation * direction * light.range;
                }
            }
        }

        // An interior room's box: its walls' centre lines, floor to ceiling.
        public static Bounds RoomBox(RoomVolume room)
        {
            float floor = room.bounds.min.y + 0.05f;
            float top = floor < -1f ? -0.2f : 3f;
            var box = new Bounds();
            box.SetMinMax(V(room.bounds.min.x, floor, room.bounds.min.z), V(room.bounds.max.x, top, room.bounds.max.z));
            return box;
        }

        static string PathOf(Transform t) => t.parent == null ? t.name : PathOf(t.parent) + "/" + t.name;
        // ---- Bake (after the scene is saved) ----

        public static void AfterSave(UnityEngine.SceneManagement.Scene scene, List<string> problems)
        {
            var watch = Stopwatch.StartNew();
            var found = new List<string>();
            BakeTrace.Begin();
            try
            {
                Bake(scene, found);
            }
            catch (Exception e)
            {
                found.Add("Lighting bake failed: " + e);
            }
            finally
            {
                BakeTrace.End();
            }

            Debug.Log($"[DryRun] Lighting bake: {watch.Elapsed.TotalSeconds:F1} s, {found.Count} problems.");
            if (found.Count == 0) return;
            problems.AddRange(found);
            foreach (string line in found) Debug.LogError("[DryRun] " + line);
            Directory.CreateDirectory("Builds");
            File.AppendAllLines("Builds/audit.txt", found);
            throw new InvalidOperationException("Jeweller lighting problems:\n" + string.Join("\n", found));
        }

        static void Bake(UnityEngine.SceneManagement.Scene scene, List<string> problems)
        {
            GameObject level = GameObject.Find("Level");
            PhaseLighting phase = level.GetComponentInChildren<PhaseLighting>(true);
            Transform bakedNight = level.transform.Find("Lighting/Baked/Night");
            Transform bakedDay = level.transform.Find("Lighting/Baked/Day");

            var settings = AssetDatabase.LoadAssetAtPath<LightingSettings>(LightingSettingsPath);
            if (settings == null)
            {
                settings = new LightingSettings { name = "Jeweller" };
                AssetDatabase.CreateAsset(settings, LightingSettingsPath);
            }

            settings.bakedGI = true;
            settings.realtimeGI = false;
            settings.lightmapper = LightingSettings.Lightmapper.ProgressiveGPU;
            settings.mixedBakeMode = MixedLightingMode.IndirectOnly;
            settings.ao = false;
            // Probe-only bake: more samples than the defaults (32 direct, 512 indirect, 256 environment) cost seconds and
            // keep the bake noise between two rebuilds well inside the exposure bands (ART_BIBLE 5.1).
            settings.directSampleCount = 128;
            settings.indirectSampleCount = 1024;
            settings.environmentSampleCount = 512;
            EditorUtility.SetDirty(settings);
            Lightmapping.lightingSettings = settings;

            // A fresh baking set every build: no probe data from an older layout survives into this one.
            foreach (string stale in Directory.GetFiles(Generated, "Jeweller APV*"))
                if (!stale.EndsWith(".meta")) AssetDatabase.DeleteAsset(stale.Replace('\\', '/'));
            var set = AssetDatabase.LoadAssetAtPath<ProbeVolumeBakingSet>(BakingSetPath);
            if (set == null)
            {
                set = ScriptableObject.CreateInstance<ProbeVolumeBakingSet>();
                set.name = "Jeweller APV";
                AssetDatabase.CreateAsset(set, BakingSetPath);
            }

            set.minDistanceBetweenProbes = 0.5f;
            set.simplificationLevels = 2;
            string sceneGuid = AssetDatabase.AssetPathToGUID(scene.path);
            set.TryAddScene(sceneGuid);
            MethodInfo owner = typeof(ProbeVolumeBakingSet).GetMethod("GetBakingSetForScene", BindingFlags.Static | BindingFlags.NonPublic,
                null, new[] { typeof(string) }, null);
            var current = owner != null ? owner.Invoke(null, new object[] { sceneGuid }) as ProbeVolumeBakingSet : set;
            if (current != set)
            {
                problems.Add($"Lighting bake: the scene belongs to the baking set {AssetDatabase.GetAssetPath(current)}, not {BakingSetPath}");
                return;
            }
            set.TryAddScenario(PhaseLighting.NightScenario);
            set.TryAddScenario(PhaseLighting.DayScenario);
            foreach (string other in new List<string>(set.lightingScenarios))
                if (other != PhaseLighting.NightScenario && other != PhaseLighting.DayScenario) set.RemoveScenario(other);
            EditorUtility.SetDirty(set);
            AssetDatabase.SaveAssets();
            // Chaining rule (TDD 8e.12). The probe system is started before the first bake and holds the set from then on:
            // attached here, not through the one-shot schedule the reference volume keeps while no render pipeline exists.
            if (!StartProbeSystem())
            {
                problems.Add("Lighting bake: the adaptive probe volume system did not start (no render pipeline); the probes cannot be baked");
                return;
            }
            ProbeReferenceVolume.instance.SetActiveBakingSet(set);
            if (ProbeReferenceVolume.instance.currentBakingSet != set)
            {
                problems.Add("Lighting bake: the reference volume did not take the baking set");
                return;
            }
            BakeTrace.Note("set attached", true);
            EditorSceneManager.SaveScene(scene);

            int count = phase.reflectionProbes.Length;
            var dayTextures = new Texture[count];
            var nightTextures = new Texture[count];
            foreach (bool day in new[] { false, true })
            {
                string scenario = day ? PhaseLighting.DayScenario : PhaseLighting.NightScenario;
                var watch = Stopwatch.StartNew();
                phase.ApplyLights(day);
                SetEnabled(bakedNight, !day);
                SetEnabled(bakedDay, day);
                if (!BakeProbes(set, scenario, problems)) break;

                Texture[] textures = day ? dayTextures : nightTextures;
                for (int i = 0; i < count; i++)
                {
                    ReflectionProbe probe = phase.reflectionProbes[i];
                    string path = $"{Generated}/{probe.name} {scenario}.exr";
                    if (!Lightmapping.BakeReflectionProbe(probe, path)) problems.Add($"Lighting bake: {probe.name} ({scenario}) did not bake");
                    AssetDatabase.ImportAsset(path);
                    textures[i] = AssetDatabase.LoadAssetAtPath<Texture>(path);
                }

                Debug.Log($"[DryRun] Lighting bake: {scenario} probes and {count} reflection probes in {watch.Elapsed.TotalSeconds:F1} s.");
            }

            // The scene is saved in its night state. Baked-only lights are off (the probes carry them) and drop their
            // shadow flag, so nothing counts them as real-time shadow casters.
            phase.dayReflections = dayTextures;
            phase.nightReflections = nightTextures;
            phase.ApplyLights(false);
            if (!SetScenario(set, PhaseLighting.NightScenario))
                problems.Add("Lighting bake: the probes could not be switched back to Night after the bake; the probe data would not load at run time. Rebuild the level");
            phase.ApplyProbes(false);
            SetEnabled(bakedNight, false);
            SetEnabled(bakedDay, false);
            foreach (Light light in Object.FindObjectsByType<Light>(FindObjectsInactive.Include))
                if (light.gameObject.scene == scene && IsBaked(light)) light.shadows = LightShadows.None;
            if (!set.HasBakedData(PhaseLighting.DayScenario) || !set.HasBakedData(PhaseLighting.NightScenario))
                problems.Add("Lighting bake: the Day and Night probe data are not both present at the end of the bake");
            EditorUtility.SetDirty(set);
            EditorUtility.SetDirty(phase);
            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            if (problems.Count == 0) VerifyLoad(set, problems);
        }

        // One probe bake, proved by the data it wrote. AdaptiveProbeVolumes.FinalizeBake logs and swallows any exception
        // of its write (ProbeGIBaking.cs 1194), and Lightmapping.Bake still returns true. Write keys the scenario by the
        // reference volume's scenario (ProbeGIBaking.Serialization.cs 1141), null once the volume has dropped the set:
        // the scenario is then left as an empty entry that HasBakedData counts. A reset of the probe system during the
        // first bake of a fresh set (the render pipeline recreated, the scene's probe data re-registered: both reproduced
        // with DRYRUN_BAKE_FAULT) drops the set for good, because the scene's per-scene data only names the set once
        // the first write has run. So a bake counts when its scenario's files are on disk; a failed one is baked again
        // with the set re-attached, and by then the per-scene data names the set, so a second reset recovers by itself.
        const int BakeAttempts = 3;

        static bool BakeProbes(ProbeVolumeBakingSet set, string scenario, List<string> problems)
        {
            for (int attempt = 1; attempt <= BakeAttempts; attempt++)
            {
                if (ProbeReferenceVolume.instance.currentBakingSet != set) ProbeReferenceVolume.instance.SetActiveBakingSet(set);
                // The guard of the first fix (cycle m16): a switch that does not hold is a build problem, not a warning.
                if (!SetScenario(set, scenario))
                {
                    problems.Add($"Lighting bake: the reference volume lost the baking set before the {scenario} bake; the probe data of this build does not load at run time. Rebuild the level");
                    return false;
                }

                var errors = new List<string>();
                Application.LogCallback capture = (message, stack, type) =>
                {
                    // The swallowed exception arrives as an error whose text carries the APV frames; matching the stack
                    // argument alone missed it in batch-mode builds.
                    if (type == LogType.Exception || (type == LogType.Error && (message + stack).Contains("AdaptiveProbeVolumes")))
                        errors.Add(message.Split('\n')[0]);
                };
                bool completed;
                BakeTrace.Note($"{scenario} bake {attempt} start", true);
                Application.logMessageReceived += capture;
                try
                {
                    completed = Lightmapping.Bake();
                }
                finally
                {
                    Application.logMessageReceived -= capture;
                }
                BakeTrace.Note($"{scenario} bake {attempt} end", true);

                List<string> missing = ScenarioDataProblems(set, scenario);
                string fault = !completed ? "the bake did not complete"
                    : errors.Count > 0 ? "the probe bake logged " + errors[0]
                    : missing.Count > 0 ? missing[0]
                    : ProbeReferenceVolume.instance.currentBakingSet != set ? "the reference volume dropped the baking set during the bake"
                    : null;
                if (fault == null)
                {
                    if (attempt > 1) Debug.LogWarning($"[DryRun] Lighting bake: the {scenario} probes baked on attempt {attempt}.");
                    return true;
                }

                Debug.LogWarning($"[DryRun] Lighting bake: {scenario} probe bake attempt {attempt} failed: {fault}");
                if (attempt == BakeAttempts)
                    problems.Add($"Lighting bake: the {scenario} probe bake failed {BakeAttempts} times (last: {fault}); the probe data of this build does not load at run time");
            }

            return false;
        }

        // A batch-mode editor has no render pipeline until something renders, and the reference volume starts with it.
        static bool StartProbeSystem()
        {
            if (!ProbeReferenceVolume.instance.isInitialized) RenderOnce();
            return ProbeReferenceVolume.instance.isInitialized;
        }

        static void RenderOnce()
        {
            var go = new GameObject("Probe System Start") { hideFlags = HideFlags.HideAndDontSave };
            var texture = new RenderTexture(16, 16, 24);
            try
            {
                var camera = go.AddComponent<Camera>();
                camera.enabled = false;
                camera.targetTexture = texture;
                camera.Render();
                camera.targetTexture = null;
            }
            finally
            {
                Object.DestroyImmediate(go);
                texture.Release();
                Object.DestroyImmediate(texture);
            }
        }

        // The build proves its own result: both scenarios' files are on disk, and the set loads each scenario the way a
        // phase load does (PhaseLighting: release the set, select the scenario, attach), resolving the cells of every
        // scenario as the player does. Any error logged on the way is a build problem. Ends on Night, the saved state.
        static void VerifyLoad(ProbeVolumeBakingSet set, List<string> problems)
        {
            foreach (string missing in ScenarioDataProblems(set, PhaseLighting.NightScenario, PhaseLighting.DayScenario))
                problems.Add($"Lighting bake: {missing}; the probe data of this build does not load at run time");
            if (problems.Count > 0) return;

            ProbeReferenceVolume volume = ProbeReferenceVolume.instance;
            MethodInfo select = SetActiveScenarioMethod();
            foreach (string scenario in new[] { PhaseLighting.DayScenario, PhaseLighting.NightScenario })
            {
                var errors = new List<string>();
                Application.LogCallback capture = (message, stack, type) =>
                {
                    if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert) errors.Add(message.Split('\n')[0]);
                };
                Application.logMessageReceived += capture;
                try
                {
                    volume.SetActiveBakingSet(null);
                    select.Invoke(set, new object[] { scenario, false });
                    volume.SetActiveBakingSet(set);
                    volume.PerformPendingOperations();
                }
                finally
                {
                    Application.logMessageReceived -= capture;
                }

                int cells = Read(volume, "cells") is System.Collections.ICollection loaded ? loaded.Count : -1;
                if (errors.Count > 0) problems.Add($"Lighting bake: loading the {scenario} probe data logged: {errors[0]}");
                else if (volume.currentBakingSet != set || volume.lightingScenario != scenario)
                    problems.Add($"Lighting bake: the {scenario} probe data did not load (reference volume on {volume.lightingScenario ?? "no set"})");
                else if (cells == 0) problems.Add($"Lighting bake: loading the {scenario} probe data resolved no cells");
                else Debug.Log($"[DryRun] Lighting bake: the {scenario} probe data loads ({(cells < 0 ? "cell count not readable" : cells + " cells")}).");
            }
        }

        // The files the player reads for each named scenario, and the shared files, are on disk: the check behind the
        // run-time error "One or more data file missing for baking set ..." (ProbeVolumeBakingSet.ResolvePerScenarioCellData).
        // Public for LightingTests. Throws if the engine members it reads are gone, so a package update cannot turn it off.
        public static List<string> ScenarioDataProblems(ProbeVolumeBakingSet set, params string[] scenarioNames)
        {
            var problems = new List<string>();
            if (set == null)
            {
                problems.Add("no baking set");
                return problems;
            }

            FieldInfo field = typeof(ProbeVolumeBakingSet).GetField("scenarios", BindingFlags.Instance | BindingFlags.NonPublic);
            if (!(field?.GetValue(set) is System.Collections.IDictionary scenarios))
                throw new MissingMemberException("ProbeVolumeBakingSet.scenarios not found: the probe data check cannot run");
            bool l2 = ProbeReferenceVolume.instance.shBands == ProbeVolumeSHBands.SphericalHarmonicsL2;
            if (!OnDisk(Read(set, "cellSharedDataAsset")) || !OnDisk(Read(set, "cellBricksDataAsset")))
                problems.Add($"{set.name}: the shared probe data files are missing");
            foreach (string name in scenarioNames)
            {
                if (!scenarios.Contains(name))
                    problems.Add($"{set.name}: the {name} scenario has no probe data");
                else if (!OnDisk(Read(scenarios[name], "cellDataAsset")) || (l2 && !OnDisk(Read(scenarios[name], "cellOptionalDataAsset"))))
                    problems.Add($"{set.name}: the {name} probe data files are missing");
            }
            return problems;
        }

        static bool OnDisk(object streamable)
        {
            if (streamable == null) return false;
            MethodInfo exists = streamable.GetType().GetMethod("FileExists", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic,
                null, Type.EmptyTypes, null);
            if (exists == null) throw new MissingMemberException("ProbeVolumeStreamableAsset.FileExists not found: the probe data check cannot run");
            return (bool)exists.Invoke(streamable, null);
        }

        static object Read(object target, string name)
        {
            if (target == null) return null;
            const BindingFlags any = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
            FieldInfo field = target.GetType().GetField(name, any);
            if (field != null) return field.GetValue(target);
            PropertyInfo property = target.GetType().GetProperty(name, any);
            if (property != null) return property.GetValue(target);
            throw new MissingMemberException(target.GetType().Name + "." + name + " not found");
        }

        static MethodInfo SetActiveScenarioMethod() =>
            typeof(ProbeVolumeBakingSet).GetMethod("SetActiveScenario", BindingFlags.Instance | BindingFlags.NonPublic, null, new[] { typeof(string), typeof(bool) }, null)
            ?? throw new MissingMemberException("ProbeVolumeBakingSet.SetActiveScenario(string, bool) not found");

        static void FreezePlacement(ProbeVolumeBakingSet set, bool freeze)
        {
            FieldInfo field = typeof(ProbeVolumeBakingSet).GetField("freezePlacement", BindingFlags.Instance | BindingFlags.NonPublic);
            if (field != null) field.SetValue(set, freeze);
            Type driver = Type.GetType("UnityEngine.Rendering.AdaptiveProbeVolumes, Unity.RenderPipelines.Core.Editor");
            FieldInfo flag = driver?.GetField("isFreezingPlacement", BindingFlags.Static | BindingFlags.NonPublic);
            if (flag != null) flag.SetValue(null, freeze);
            else if (freeze) Debug.LogWarning("[DryRun] Lighting bake: cannot freeze probe placement (AdaptiveProbeVolumes.isFreezingPlacement not found)");
        }

        static void SetEnabled(Transform group, bool on)
        {
            foreach (Light light in group.GetComponentsInChildren<Light>(true)) light.enabled = on;
        }

        // The switch the Lighting window uses: the baking set and the loaded probe data both follow. (A scenario that has
        // never been baked logs one error on the first build.)
        static bool SetScenario(ProbeVolumeBakingSet set, string scenario)
        {
            // The baking set's own field decides where a bake writes; the reference volume's decides what is loaded.
            MethodInfo own = typeof(ProbeVolumeBakingSet).GetMethod("SetActiveScenario", BindingFlags.Instance | BindingFlags.NonPublic,
                null, new[] { typeof(string), typeof(bool) }, null);
            own?.Invoke(set, new object[] { scenario, false });
            if (ProbeReferenceVolume.instance.currentBakingSet == set) ProbeReferenceVolume.instance.lightingScenario = scenario;
            bool switched = ProbeReferenceVolume.instance.lightingScenario == scenario;
            if (!switched)
                Debug.LogWarning($"[DryRun] Lighting bake: the probes are on {ProbeReferenceVolume.instance.lightingScenario}, not {scenario}");
            return switched;
        }

        // Bake-chain trace and fault hook (feature/M6-bake-chain), off unless asked for. DRYRUN_BAKE_TRACE=1 logs the
        // reference volume's hold on the baking set at every point the editor lets us look during the bakes.
        // DRYRUN_BAKE_FAULT=pipeline|perscene forces, at the start of every probe bake (after the bake is set up, before it
        // writes), one of the two resets that drop the set: the render pipeline recreated, or the scene's per-scene probe
        // data re-registered. Either one reproduces the fault of 28-11-2026 on the old chain.
        internal static class BakeTrace
        {
            static bool on;
            static string last;
            static readonly BindingFlags Any = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;

            public static void Begin()
            {
                on = Environment.GetEnvironmentVariable("DRYRUN_BAKE_TRACE") == "1" ||
                    !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("DRYRUN_BAKE_FAULT"));
                if (!on) return;
                last = null;
                RenderPipelineManager.activeRenderPipelineCreated += Created;
                RenderPipelineManager.activeRenderPipelineDisposed += Disposed;
                RenderPipelineManager.beginContextRendering += Rendering;
                AssemblyReloadEvents.beforeAssemblyReload += Reload;
                EditorSceneManager.sceneSaving += Saving;
                Lightmapping.bakeStarted += Started;
                Lightmapping.bakeCompleted += Completed;
                Note("trace begin", true);
            }

            public static void End()
            {
                if (!on) return;
                Note("trace end", true);
                RenderPipelineManager.activeRenderPipelineCreated -= Created;
                RenderPipelineManager.activeRenderPipelineDisposed -= Disposed;
                RenderPipelineManager.beginContextRendering -= Rendering;
                AssemblyReloadEvents.beforeAssemblyReload -= Reload;
                EditorSceneManager.sceneSaving -= Saving;
                Lightmapping.bakeStarted -= Started;
                Lightmapping.bakeCompleted -= Completed;
                on = false;
            }

            static void Created() => Note("pipeline created", true);
            static void Disposed() => Note("pipeline disposed", true);
            static void Rendering(ScriptableRenderContext context, List<Camera> cameras) => Note("render");
            static void Reload() => Note("assembly reload", true);
            static void Saving(UnityEngine.SceneManagement.Scene scene, string path) => Note("scene saving", true);
            static void Started()
            {
                Note("lightmapping started", true);
                Inject();
            }

            static void Inject()
            {
                string fault = Environment.GetEnvironmentVariable("DRYRUN_BAKE_FAULT");
                if (string.IsNullOrEmpty(fault)) return;
                if (fault == "pipeline")
                {
                    MethodInfo cleanup = typeof(RenderPipelineManager).GetMethod("CleanupRenderPipeline", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public);
                    if (cleanup == null) throw new MissingMemberException("RenderPipelineManager.CleanupRenderPipeline not found: the pipeline fault cannot be injected");
                    Debug.LogWarning("[DryRun] BakeTrace inject: render pipeline cleaned up");
                    cleanup.Invoke(null, null);
                }
                else if (fault == "perscene")
                {
                    foreach (ProbeVolumePerSceneData data in Object.FindObjectsByType<ProbeVolumePerSceneData>(FindObjectsInactive.Include))
                    {
                        Debug.LogWarning("[DryRun] BakeTrace inject: per-scene data disabled and enabled");
                        data.enabled = false;
                        data.enabled = true;
                    }
                }
                Note("after inject", true);
            }
            static void Completed() => Note("lightmapping completed", true);
            public static void Imported(string[] imported) => Note("import " + string.Join(",", imported));

            public static void Note(string where, bool always = false)
            {
                if (!on) return;
                string state = State();
                if (!always && state == last) return;
                last = state;
                Debug.Log($"[DryRun] BakeTrace {where}: {state}");
            }

            static object Read(object target, string name)
            {
                if (target == null) return null;
                Type type = target.GetType();
                FieldInfo field = type.GetField(name, Any);
                if (field != null) return field.GetValue(target);
                PropertyInfo property = type.GetProperty(name, Any);
                return property != null ? property.GetValue(target) : "<no " + name + ">";
            }

            static string Name(Object o) => o == null ? "null" : o.name + "#" + o.GetEntityId();

            static string State()
            {
                ProbeReferenceVolume prv = ProbeReferenceVolume.instance;
                object reference = Read(prv, "m_CurrentBakingSetReference");
                var lazy = Read(prv, "m_LazyBakingSet") as Object;
                var data = new List<string>();
                if (Read(prv, "perSceneDataList") is System.Collections.IEnumerable list)
                    foreach (object item in list)
                        data.Add(item is ProbeVolumePerSceneData d ? (d == null ? "destroyed" : Name(d.bakingSet)) : "?");
                return $"init={prv.isInitialized} prvInit={Read(prv, "m_ProbeReferenceVolumeInit")} set={Name(prv.currentBakingSet)} " +
                    $"ref={Read(reference, "m_EntityId")} scenario={prv.lightingScenario ?? "null"} lazy={Name(lazy)} perScene=[{string.Join(",", data)}] " +
                    $"pipeline={(RenderPipelineManager.currentPipeline == null ? "none" : RenderPipelineManager.currentPipeline.GetHashCode().ToString())}";
            }
        }

        sealed class BakeTraceImports : AssetPostprocessor
        {
            static void OnPostprocessAllAssets(string[] imported, string[] deleted, string[] moved, string[] movedFrom) =>
                BakeTrace.Imported(imported);
        }
        // ---- Albedo measurement (before re-keying any light, lesson 7) ----

        // ART_BIBLE 3.2, sRGB, per generated surface class.
        static readonly (string surface, string lo, string hi)[] AlbedoTargets =
        {
            ("PlasterFront", "#D8D2C6", "#E6E1D6"), ("PlasterBack", "#BFBAB0", "#CFCAC0"), ("CeilingTile", "#D9D9D4", "#D9D9D4"),
            ("Terrazzo", "#B9B3A8", "#B9B3A8"), ("Vinyl", "#6F7470", "#857F75"), ("Concrete", "#8C8A86", "#9E9B95"),
            ("Veneer", "#6B4A32", "#8A6345"), ("SteelPainted", "#3B3F44", "#5A5F66"), ("Stainless", "#B8BBBE", "#B8BBBE"),
            ("Brick", "#7E4A3A", "#9A5E4A"), ("Asphalt", "#3A3A3C", "#4A4A4C"), ("Paving", "#8E8B85", "#A19D96"),
            ("Fabric", "#2E3A4A", "#2E3A4A"),
        };

        // Dry Run > measure: every art material's mean albedo as rendered (its base map's mean times its base colour),
        // in sRGB and as linear luminance, against its class's ART_BIBLE 3.2 range. Written to Builds/albedo.txt.
        public static void MeasureAlbedo()
        {
            var lines = new List<string> { "material\tsurface\tmean sRGB\tlinear luminance\ttarget\tinside (+-5%)" };
            foreach (string guid in AssetDatabase.FindAssets("t:Material", new[] { Root + "/Materials/Art" }))
            {
                var material = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(guid));
                if (material == null || !material.HasProperty("_BaseColor")) continue;
                Color tint = material.GetColor("_BaseColor").linear;
                Texture map = material.GetTexture("_BaseMap");
                Color mean = Color.white;
                string surface = "-";
                if (map != null)
                {
                    string file = AssetDatabase.GetAssetPath(map);
                    surface = map.name.StartsWith("TG_") ? map.name.Substring(3).Replace("_BC", "") : map.name;
                    var image = new Texture2D(2, 2);
                    image.LoadImage(File.ReadAllBytes(file));
                    double r = 0, g = 0, b = 0;
                    Color32[] px = image.GetPixels32();
                    foreach (Color32 p in px)
                    {
                        r += Mathf.GammaToLinearSpace(p.r / 255f);
                        g += Mathf.GammaToLinearSpace(p.g / 255f);
                        b += Mathf.GammaToLinearSpace(p.b / 255f);
                    }

                    mean = new Color((float)(r / px.Length), (float)(g / px.Length), (float)(b / px.Length));
                    Object.DestroyImmediate(image);
                }

                Color linear = new Color(mean.r * tint.r, mean.g * tint.g, mean.b * tint.b);
                Color srgb = linear.gamma;
                float luminance = 0.2126f * linear.r + 0.7152f * linear.g + 0.0722f * linear.b;
                string target = "-", inside = "-";
                foreach (var row in AlbedoTargets)
                {
                    if (row.surface != surface || material.GetColor("_BaseColor") != Color.white) continue;
                    Color lo = Hex(row.lo), hi = Hex(row.hi);
                    bool ok = true;
                    for (int c = 0; c < 3; c++)
                        ok &= srgb[c] >= Mathf.Min(lo[c], hi[c]) - 0.05f && srgb[c] <= Mathf.Max(lo[c], hi[c]) + 0.05f;
                    target = row.lo + ".." + row.hi;
                    inside = ok ? "yes" : "NO";
                }

                lines.Add($"{material.name}\t{surface}\t#{ColorUtility.ToHtmlStringRGB(srgb)}\t{luminance:F3}\t{target}\t{inside}");
            }

            Directory.CreateDirectory("Builds");
            File.WriteAllLines("Builds/albedo.txt", lines);
            Debug.Log("[DryRun] Albedo:\n" + string.Join("\n", lines));
        }

        // ---- Fittings ----

        sealed class Fittings
        {
            public Material housing, warm, cool, display, green, red, amber, orange, dark, cone;

            public static Fittings Load() => new Fittings
            {
                housing = Mat("Prop", new Color(0.44f, 0.5f, 0.46f)),
                warm = Emissive("Fitting Warm", Hex("#FFF1DC"), 4f),
                cool = Emissive("Fitting Batten", Hex("#F4F7FF"), 3f),
                display = Emissive("Fitting Display", Hex("#FFF6E8"), 3f),
                green = Emissive("Exit Green", Hex("#3DDC84"), 4f),
                red = Emissive("LED Red", Hex("#FF3B2F"), 5f),
                amber = Emissive("LED Amber", Hex("#FFB000"), 5f),
                orange = Emissive("Strobe Orange", Hex("#FF6A00"), 6f),
                dark = Emissive("Fitting Off", new Color(0.16f, 0.16f, 0.16f), 0f),
                cone = ConeMaterial(),
            };
        }

        // Batch 04: the exit sign's legend and its white running man. At the Exit Green x4 of the stand-in the legend
        // clipped to white under the night exposure (+2 stops, ACES) and lost its green (review round 2); these keep the
        // face green and the figure white.
        public static float ExitLegendStrength = 1.2f, ExitFigureStrength = 1.2f;

        // The fitting materials by role, for SecurityArtPass, which puts them on the batch 04 models' emitter parts.
        public static Material FittingMaterial(string role)
        {
            Fittings fit = Fittings.Load();
            switch (role)
            {
                case "warm": return fit.warm;
                case "cool": return fit.cool;
                case "display": return fit.display;
                case "green": return fit.green;
                case "red": return fit.red;
                case "orange": return fit.orange;
                case "exit legend": return Glowing(Emissive("Exit Legend", Hex("#3DDC84"), ExitLegendStrength));
                case "exit figure": return Glowing(Emissive("Exit Figure", Hex("#F4FFF8"), ExitFigureStrength));
                default: throw new ArgumentException("LightingPass: no fitting material " + role);
            }
        }

        // The URP Lit import step sets _EMISSION from the material's global illumination flag: EmissiveIsBlack (Emissive's
        // default) switches the keyword off again the first time the editor reimports the file, and the legend and the figure
        // stop emitting. The two batch 04 exit sign materials are not baked, so they take the realtime flag instead.
        static Material Glowing(Material material)
        {
            material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            material.EnableKeyword("_EMISSION");
            EditorUtility.SetDirty(material);
            return material;
        }

        static Material Emissive(string name, Color colour, float strength)
        {
            string path = $"{Generated}/M_{name.Replace(' ', '_')}.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(material, path);
            }

            material.SetColor("_BaseColor", colour);
            material.SetFloat("_Smoothness", 0.5f);
            material.SetFloat("_Metallic", 0f);
            if (strength > 0f)
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", colour.linear * strength);
            }
            else
            {
                material.DisableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", Color.black);
            }

            material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack;
            EditorUtility.SetDirty(material);
            return material;
        }

        static Material ConeMaterial()
        {
            string path = Generated + "/M_BeamCone.mat";
            var shader = AssetDatabase.LoadAssetAtPath<Shader>(ConeShaderPath);
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }

            // Shared by every cone: the cone's own colour is in its mesh (BeamCone), the material stays white.
            material.shader = shader;
            material.SetColor("_BaseColor", Color.white);
            EditorUtility.SetDirty(material);
            return material;
        }

        // ---- Helpers ----

        static Color Hex(string hex) => ColorUtility.TryParseHtmlString(hex, out Color c) ? c : Color.magenta;

        static GameObject Emitter(string name, Transform parent, Vector3 min, Vector3 max, Material material)
        {
            GameObject box = Box(name, parent, min, max, material, false);
            box.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            return box;
        }

        static Light Spot(string name, Transform parent, Vector3 at, Quaternion rotation, float angle, float range, float intensity,
            Color colour, LightShadows shadows, LightmapBakeType bake)
        {
            var light = new GameObject(name).AddComponent<Light>();
            light.transform.SetParent(parent, false);
            light.transform.SetPositionAndRotation(at, rotation);
            light.type = LightType.Spot;
            light.spotAngle = angle;
            light.innerSpotAngle = angle * 0.7f;
            light.range = range;
            light.intensity = intensity;
            light.color = colour;
            light.shadows = shadows;
            light.shadowBias = 0.02f;
            light.shadowNormalBias = 0.3f;
            light.lightmapBakeType = bake;
            return light;
        }

        static Light Point(string name, Transform parent, Vector3 at, float range, float intensity, Color colour)
        {
            var light = new GameObject(name).AddComponent<Light>();
            light.transform.SetParent(parent, false);
            light.transform.position = at;
            light.type = LightType.Point;
            light.range = range;
            light.intensity = intensity;
            light.color = colour;
            light.shadows = LightShadows.None;
            light.lightmapBakeType = LightmapBakeType.Mixed;
            return light;
        }

        static void ExitSign(string name, Transform parent, Vector3 min, Vector3 max, Vector3 light, Fittings fit)
        {
            GameObject sign = Emitter(name, parent, min, max, fit.green);
            Light glow = Point(name + " Light", parent, light, 0.6f, ExitSignLight, Hex("#3DDC84"));
            AddPractical(sign, Practical.Kind.ExitSign, fit.green, fit.green, new[] { glow }, new[] { sign.GetComponent<Renderer>() }, true, true);
        }

        // A card reader's standby LED (batch 02 review, remaining point 2): standby-red, emissive only, behind the reader's
        // lens, on while the power is on, so the reader is found at night. Placed by ModelPass, which knows the lens.
        public static GameObject ReaderLed(string name, Transform parent, Vector3 min, Vector3 max)
        {
            Fittings fit = Fittings.Load();
            return Led(name, parent, min, max, Practical.Kind.Standby, fit.red, fit);
        }

        static GameObject Led(string name, Transform parent, Vector3 min, Vector3 max, Practical.Kind kind, Material on, Fittings fit)
        {
            GameObject led = Emitter(name, parent, min, max, on);
            AddPractical(led, kind, on, fit.dark, new Light[0], new[] { led.GetComponent<Renderer>() }, true, true);
            return led;
        }

        static void AddPractical(GameObject on, Practical.Kind kind, Material lit, Material dark, Light[] lights, Renderer[] emitters,
            bool day, bool night)
        {
            var practical = on.AddComponent<Practical>();
            practical.kind = kind;
            practical.onMaterial = lit;
            practical.offMaterial = dark;
            practical.lights = lights;
            practical.emitters = emitters;
            practical.day = day;
            practical.night = night;
        }
    }
}