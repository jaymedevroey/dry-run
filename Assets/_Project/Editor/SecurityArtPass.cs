using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using DryRun.Art;
using DryRun.Heist;
using DryRun.Level;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace DryRun.EditorTools
{
    // Batch 04, the security devices and light fittings (Art/Export/Batch04_SecurityFittings/metrics.json; review round 2,
    // "What the Unity import needs"), in the level. Called by ModelPass.Apply after the gear pass. Each row is one model;
    // its placements are metrics.json's, each the visual of the builder piece named there: the piece loses only its
    // MeshRenderer and MeshFilter, so its collider, sensor, interactable, read point and transform stay as they were, and
    // the model gets no collider. The models keep their hierarchy (ArtImport, nested like batch 08) and so do their
    // _LOD1 and _LOD2 files, so a moving part moves at every distance. The hooks give the game's state its visual:
    //   FuseBox:    FuseBoxPose on the fuse box (door and main switch follow the power).
    //   PanelLed:   the 'Panel LED' practical switches the panel's own LED_Power.
    //   Camera:     the head part rides under the game's Head (identity, so the code's pitch and yaw turn it); a
    //               CameraLed practical lights LED_Status while that camera is live.
    //   Strobe:     the 'Bell Box Strobe' practical switches Lens_Strobe; the 'Alarm Strobe' light moves to Strobe_Point.
    //   ExitSign:   the sign's practical switches Legend only; the figure and the charge LED are always lit (review B5).
    //   Mains:      the fitting's practical switches its Diffuser, lit in its colour, opal when off.
    //   Contact:    the magnet rides on the moving leaf (window pane, hatch lid).
    // The PIR is built for M7 and stays out of L1 (review ruling). No gameplay position moves: the camera's sight and
    // beam stay at the head pivot (Lens_Point is a gameplay ticket).
    public static class SecurityArtPass
    {
        public const string Folder = LevelKit.Root + "/Art/Security";
        public const string MetricsPath = "Art/Export/Batch04_SecurityFittings/metrics.json";

        public enum Hook { None, FuseBox, PanelLed, Camera, Strobe, ExitSign, Mains, Contact }

        public sealed class Row
        {
            public string model;
            public Hook hook;
            public string role;          // Mains: the lit fitting material (LightingPass.FittingMaterial)
            public string[] replaces;    // renderers removed, relative to the piece ("" the piece itself)
            public string practical;     // the object that carries the practical (path under Level), when not the piece
            public string magnetOn;      // Contact: the door whose leaf the magnet rides on
        }

        static readonly string[] Self = { "" };

        public static readonly Row[] Table =
        {
            new Row { model = "SM_Sec_FuseBox_A", hook = Hook.FuseBox, replaces = Self },
            new Row { model = "SM_Sec_AlarmPanel_A", hook = Hook.PanelLed, replaces = Self, practical = "Lighting/Night/Panel LED" },
            new Row { model = "SM_Sec_Camera_A", hook = Hook.Camera, replaces = new[] { "Plate", "Stem", "Head/Housing" } },
            new Row { model = "SM_Sec_GlassBreak_A", hook = Hook.None, replaces = Self },
            new Row { model = "SM_Sec_BellBox_A", hook = Hook.Strobe, replaces = Self, practical = "Lighting/Night/Bell Box Strobe" },
            new Row { model = "SM_Sec_Contact_Window_A", hook = Hook.Contact, replaces = Self, magnetOn = "Traversals/Basement Window/Window Pane" },
            new Row { model = "SM_Sec_Contact_HeavyDuty_A", hook = Hook.Contact, replaces = Self, magnetOn = "Traversals/Roof Hatch/Hatch Lid" },
            new Row { model = "SM_Fit_ExitSign_A", hook = Hook.ExitSign, replaces = Self },
            new Row { model = "SM_Fit_Downlight_A", hook = Hook.Mains, role = "warm", replaces = Self },
            new Row { model = "SM_Fit_Downlight_Security_A", hook = Hook.Mains, role = "warm", replaces = Self },
            new Row { model = "SM_Fit_Batten_A", hook = Hook.Mains, role = "cool", replaces = Self },
            new Row { model = "SM_Fit_LEDProfile_Window_A", hook = Hook.Mains, role = "display", replaces = Self },
            new Row { model = "SM_Fit_LEDStrip_Island_A", hook = Hook.Mains, role = "display", replaces = Self },
        };

        // The part names of a model (metrics.json part names, without the _LOD suffix the LOD files add).
        public sealed class PartNames
        {
            public string door, main, head, led, magnet, figure, charge, strobePoint;
        }

        public static readonly Dictionary<string, PartNames> Parts = new Dictionary<string, PartNames>
        {
            ["SM_Sec_FuseBox_A"] = new PartNames { door = "FuseBox_Door", main = "FuseBox_Main_Switch" },
            ["SM_Sec_AlarmPanel_A"] = new PartNames { led = "AlarmPanel_LED_Power" },
            ["SM_Sec_Camera_A"] = new PartNames { head = "Camera_Head", led = "Camera_LED_Status" },
            ["SM_Sec_GlassBreak_A"] = new PartNames(),
            ["SM_Sec_BellBox_A"] = new PartNames { led = "BellBox_Lens_Strobe", strobePoint = "Strobe_Point" },
            ["SM_Sec_Contact_Window_A"] = new PartNames { magnet = "ContactWindow_Magnet" },
            ["SM_Sec_Contact_HeavyDuty_A"] = new PartNames { magnet = "ContactHatch_Magnet" },
            ["SM_Fit_ExitSign_A"] = new PartNames { led = "ExitSign_Legend", figure = "ExitSign_Legend_Figure", charge = "ExitSign_LED_Charge" },
            ["SM_Fit_Downlight_A"] = new PartNames { led = "Downlight_Diffuser" },
            ["SM_Fit_Downlight_Security_A"] = new PartNames { led = "DownlightSec_Diffuser" },
            ["SM_Fit_Batten_A"] = new PartNames { led = "Batten_Diffuser" },
            ["SM_Fit_LEDProfile_Window_A"] = new PartNames { led = "LEDWindow_Diffuser" },
            ["SM_Fit_LEDStrip_Island_A"] = new PartNames { led = "LEDIsland_Diffuser" },
        };

        // Placements that differ from metrics.json's, and why (the level is the truth where the review set was not).
        public static readonly Dictionary<string, (Vector3 offset, string why)> Moves = new Dictionary<string, (Vector3, string)>
        {
            // The staff room's ceiling hole ends at x 1.2 (JewellerBuilder ceilingHole 0.3..1.2); the review set cut it to
            // 1.25 under the 1 m lid. On the metrics placement the switch body stood 34 to 50 mm inside the slab.
            ["Roof Hatch Contact"] = (new Vector3(-0.05f, 0f, 0f), "onto the level's hatch reveal at x 1.2 (the review set's opening ended at 1.25)"),
            // Batch 06: the fascia board (SM_Shopfront_Fascia_A, z -0.15..-0.1) is fixed on the brick face; the bell box sits
            // on its BellBox_Mount panel, 50 mm forward of the brick.
            ["Bell Box"] = (new Vector3(0f, 0f, -0.05f), "onto the batch 06 fascia's bell box panel (BellBox_Mount, z -0.15)"),
        };

        public sealed class Placement
        {
            public string instance, piece;
            public Vector3 at;
            public float yaw;
        }

        // metrics.json placements of a model: the builder piece (path under Level), position and yaw.
        public static List<Placement> Placements(string model)
        {
            var list = new List<Placement>();
            var root = (Dictionary<string, object>)DoorRefit.Json.Parse(File.ReadAllText(MetricsPath));
            var m = (Dictionary<string, object>)((Dictionary<string, object>)root["models"])[model];
            if (!m.TryGetValue("placements", out object ps)) return list;
            foreach (object o in (List<object>)ps)
            {
                var p = (Dictionary<string, object>)o;
                var v = (List<object>)p["unity_position"];
                string builder = (string)p["builder"];
                int cut = builder.IndexOf(" (", StringComparison.Ordinal);
                if (cut > 0) builder = builder.Substring(0, cut);
                if (builder.StartsWith("Level/", StringComparison.Ordinal)) builder = builder.Substring(6);
                var placement = new Placement
                {
                    instance = (string)p["instance"],
                    piece = builder,
                    at = new Vector3((float)(double)v[0], (float)(double)v[1], (float)(double)v[2]),
                    yaw = (float)(double)p["unity_yaw"],
                };
                if (Moves.TryGetValue(placement.instance, out var move)) placement.at += move.offset;
                list.Add(placement);
            }

            return list;
        }

        public static void Apply(Transform level, List<string> problems, List<string> report)
        {
            report.Add("");
            report.Add("Security art pass (batch 04 devices and fittings): placements; moved = model bounds centre against the box it replaces");
            int placed = 0;
            foreach (Row row in Table)
                foreach (Placement p in Placements(row.model))
                    if (Place(level, row, p, problems, report)) placed++;
            report.Add($"batch 04: {placed} models placed");
            problems.AddRange(MaterialLibrary.TakeProblems());
            // The strobe light moved to the bell box's lens: the leak rule is checked again on the final lights.
            foreach (string leak in LightingPass.LeakAudit(level)) problems.Add("After the batch 04 pass: " + leak);
        }
        static bool Place(Transform level, Row row, Placement p, List<string> problems, List<string> report)
        {
            Transform piece = level.Find(p.piece);
            if (piece == null) { problems.Add($"Security art: {row.model}: no builder piece {p.piece}"); return false; }
            var replaced = new List<MeshRenderer>();
            foreach (string path in row.replaces)
            {
                Transform t = path == "" ? piece : piece.Find(path);
                MeshRenderer r = t != null ? t.GetComponent<MeshRenderer>() : null;
                if (r == null) { problems.Add($"Security art: {row.model}: no stand-in renderer {p.piece}/{path}"); continue; }
                replaced.Add(r);
            }

            if (replaced.Count == 0) return false;
            Bounds box = replaced[0].bounds;
            foreach (MeshRenderer r in replaced) box.Encapsulate(r.bounds);
            ShadowCastingMode shadows = replaced[0].shadowCastingMode;
            int layer = replaced[0].gameObject.layer;

            // A camera's model hangs on the camera (its head on the game's Head); everything else beside its piece.
            Transform parent = row.hook == Hook.Camera ? piece : piece.parent;
            GameObject model = Instantiate(row.model, parent, p.at, Quaternion.Euler(0f, p.yaw, 0f), problems, out List<GameObject> lods);
            if (model == null) return false;
            foreach (Transform t in model.GetComponentsInChildren<Transform>(true))
            {
                t.gameObject.layer = layer;
                t.gameObject.isStatic = false;
            }

            foreach (MeshRenderer r in model.GetComponentsInChildren<MeshRenderer>(true)) r.shadowCastingMode = shadows;
            Bounds art = BoundsOf(lods[0]);

            foreach (MeshRenderer r in replaced)
            {
                Object.DestroyImmediate(r.GetComponent<MeshFilter>());
                Object.DestroyImmediate(r);
            }

            PartNames names = Parts[row.model];
            var notes = new List<string>();
            Transform lodRoot = model.transform;
            switch (row.hook)
            {
                case Hook.FuseBox:
                    FuseBox(piece, model.transform, lods, names, problems, notes);
                    break;
                case Hook.PanelLed:
                case Hook.Strobe:
                {
                    Transform holder = level.Find(row.practical);
                    Practical practical = holder != null ? holder.GetComponent<Practical>() : null;
                    if (practical == null) { problems.Add($"Security art: {row.model}: no practical {row.practical}"); break; }
                    Strip(holder);
                    practical.emitters = Emitters(lods, names.led, problems, row.model);
                    practical.offMaterial = MaterialLibrary.Variant(row.hook == Hook.Strobe ? "Strobe_Lens_Off" : "Led_Red_Off");
                    if (row.hook == Hook.Strobe)
                    {
                        Transform point = Find(lods[0].transform, names.strobePoint);
                        if (point == null) { problems.Add($"Security art: {row.model}: no {names.strobePoint}"); break; }
                        foreach (Light light in practical.lights)
                        {
                            notes.Add($"  light {light.name} {light.transform.position:F4} -> {point.position:F4}");
                            light.transform.position = point.position;
                        }
                    }

                    Off(practical);
                    notes.Add($"  practical {row.practical}: {practical.emitters.Length} emitters");
                    break;
                }
                case Hook.Camera:
                {
                    Transform head = piece.Find("Head");
                    var camera = piece.GetComponent<SecurityCamera>();
                    if (head == null || camera == null) { problems.Add($"Security art: {row.model}: {p.piece} has no Head or SecurityCamera"); break; }
                    // Each LOD's head under the game's Head, at the pose it has in the model at rest: the Head turns it.
                    Renderer[] leds = Emitters(lods, names.led, problems, row.model);
                    Quaternion headRest = head.localRotation;
                    head.localRotation = Quaternion.identity;
                    foreach (GameObject lod in lods)
                    {
                        Transform part = Find(lod.transform, Lod(names.head, lod));
                        if (part == null) { problems.Add($"Security art: {row.model}: no {Lod(names.head, lod)}"); continue; }
                        Matrix4x4 rel = model.transform.worldToLocalMatrix * part.localToWorldMatrix;
                        part.SetParent(head, false);
                        part.localPosition = rel.GetColumn(3);
                        part.localRotation = rel.rotation;
                        part.localScale = Vector3.one;
                    }

                    head.localRotation = headRest;
                    var practical = model.AddComponent<Practical>();
                    practical.kind = Practical.Kind.CameraLed;
                    practical.securityCamera = camera;
                    practical.onMaterial = LightingPass.FittingMaterial("red");
                    practical.offMaterial = MaterialLibrary.Variant("Led_Red_Off");
                    practical.lights = new Light[0];
                    practical.emitters = leds;
                    Off(practical);
                    lodRoot = piece;
                    notes.Add($"  head under {p.piece}/Head; status LED practical, {practical.emitters.Length} emitters");
                    break;
                }
                case Hook.ExitSign:
                {
                    Practical practical = piece.GetComponent<Practical>();
                    if (practical == null) { problems.Add($"Security art: {row.model}: no practical on {p.piece}"); break; }
                    Material legend = LightingPass.FittingMaterial("exit legend");
                    practical.emitters = Emitters(lods, names.led, problems, row.model);
                    practical.onMaterial = legend;
                    practical.offMaterial = legend;
                    foreach (Renderer r in Emitters(lods, names.figure, problems, row.model)) r.sharedMaterial = LightingPass.FittingMaterial("exit figure");
                    foreach (Renderer r in Emitters(lods, names.charge, problems, row.model)) r.sharedMaterial = LightingPass.FittingMaterial("green");
                    Off(practical);
                    notes.Add($"  practical on the piece: legend only ({practical.emitters.Length}), figure and charge LED always lit");
                    break;
                }
                case Hook.Mains:
                {
                    Practical practical = piece.GetComponent<Practical>();
                    if (practical == null) { problems.Add($"Security art: {row.model}: no practical on {p.piece}"); break; }
                    practical.emitters = Emitters(lods, names.led, problems, row.model);
                    practical.onMaterial = LightingPass.FittingMaterial(row.role);
                    practical.offMaterial = MaterialLibrary.Variant("Diffuser_Off");
                    Off(practical);
                    // As the emitter it replaces: a fitting never shadows its own light.
                    foreach (MeshRenderer r in model.GetComponentsInChildren<MeshRenderer>(true)) r.shadowCastingMode = ShadowCastingMode.Off;
                    notes.Add($"  practical on the piece: {practical.emitters.Length} diffusers, lit {row.role}");
                    break;
                }
                case Hook.Contact:
                {
                    Transform holder = level.Find(row.magnetOn);
                    Door door = holder != null ? holder.GetComponent<Door>() : null;
                    if (door == null || door.pivot == null) { problems.Add($"Security art: {row.model}: no moving leaf {row.magnetOn}"); break; }
                    foreach (GameObject lod in lods)
                    {
                        Transform magnet = Find(lod.transform, Lod(names.magnet, lod));
                        if (magnet == null) { problems.Add($"Security art: {row.model}: no {Lod(names.magnet, lod)}"); continue; }
                        magnet.SetParent(door.pivot, true);
                    }

                    notes.Add($"  magnet on {row.magnetOn}");
                    break;
                }
            }

            Lods(row.model, lodRoot, lods, names);
            Vector3 moved = art.center - box.center;
            report.Add(string.Format(CultureInfo.InvariantCulture,
                "{0} '{1}' at {2} yaw {3} beside {4}: replaces {5} renderers; box {6} size {7}, model {8} size {9}, moved {10} ({11:0} mm)",
                row.model, p.instance, p.at.ToString("F4"), p.yaw, p.piece, replaced.Count, box.center.ToString("F4"), box.size.ToString("F3"),
                art.center.ToString("F4"), art.size.ToString("F3"), moved.ToString("F4"), moved.magnitude * 1000f));
            if (Moves.TryGetValue(p.instance, out var shift))
                report.Add(string.Format(CultureInfo.InvariantCulture, "  placed {0} off metrics.json: {1}", shift.offset.ToString("F3"), shift.why));
            report.AddRange(notes);
            return true;
        }

        // The door opens away from the wall: the sign of the hinge axis is the one that brings the leaf forward (+z).
        static void FuseBox(Transform piece, Transform model, List<GameObject> lods, PartNames names, List<string> problems, List<string> notes)
        {
            var doors = new List<Transform>();
            var mains = new List<Transform>();
            foreach (GameObject lod in lods)
            {
                Transform d = Find(lod.transform, Lod(names.door, lod)), s = Find(lod.transform, Lod(names.main, lod));
                if (d == null || s == null) { problems.Add($"Security art: fuse box {lod.name}: no door or main switch"); continue; }
                doors.Add(d);
                mains.Add(s);
            }

            if (doors.Count == 0) return;
            var pose = piece.gameObject.AddComponent<FuseBoxPose>();
            pose.doors = doors.ToArray();
            pose.switches = mains.ToArray();
            pose.doorRest = doors.ConvertAll(t => t.localRotation).ToArray();
            pose.switchRest = mains.ConvertAll(t => t.localRotation).ToArray();
            Vector3 hinge = doors[0].parent.InverseTransformDirection(model.TransformDirection(Vector3.up));
            pose.switchAxis = mains[0].parent.InverseTransformDirection(model.TransformDirection(Vector3.forward));
            MeshRenderer leaf = doors[0].GetComponent<MeshRenderer>();
            float Forward(Vector3 axis)
            {
                Quaternion rest = doors[0].localRotation;
                doors[0].localRotation = Quaternion.AngleAxis(FuseBoxPose.DoorOpen, axis) * rest;
                float z = model.InverseTransformPoint(leaf.bounds.center).z;
                doors[0].localRotation = rest;
                return z;
            }

            pose.doorAxis = Forward(hinge) >= Forward(-hinge) ? hinge : -hinge;
            pose.Snap(true);
            notes.Add(string.Format(CultureInfo.InvariantCulture, "  FuseBoxPose: {0} doors, {1} switches; open door centre {2:0.000} m in front of the wall",
                doors.Count, mains.Count, Forward(pose.doorAxis)));
        }
        // Every emitter of a practical starts on its off material (the practical switches it at its first frame).
        static void Off(Practical practical)
        {
            foreach (Renderer r in practical.emitters)
            {
                Material[] m = r.sharedMaterials;
                for (int i = 0; i < m.Length; i++)
                    if (m.Length == 1 || (m[i] != null && m[i].name.StartsWith("M_Led_Red_Off", StringComparison.Ordinal))) m[i] = practical.offMaterial;
                r.sharedMaterials = m;
            }
        }

        // The stand-in emitter's own renderer goes; its practical, lights and transform stay.
        static void Strip(Transform holder)
        {
            MeshRenderer r = holder.GetComponent<MeshRenderer>();
            if (r == null) return;
            Object.DestroyImmediate(holder.GetComponent<MeshFilter>());
            Object.DestroyImmediate(r);
        }

        // A part's name in one LOD file's copy: LOD0 as metrics.json names it, LOD1 and LOD2 with the file's suffix.
        public static string Lod(string part, GameObject lod)
        {
            int at = lod.name.IndexOf("_LOD", StringComparison.Ordinal);
            return at > 0 ? part + lod.name.Substring(at) : part;
        }

        static Renderer[] Emitters(List<GameObject> lods, string part, List<string> problems, string model)
        {
            var list = new List<Renderer>();
            if (part == null) return list.ToArray();
            foreach (GameObject lod in lods)
            {
                Transform t = Find(lod.transform, Lod(part, lod));
                MeshRenderer r = t != null ? t.GetComponent<MeshRenderer>() : null;
                if (r == null) { problems.Add($"Security art: {model}: no emitter {Lod(part, lod)}"); continue; }
                list.Add(r);
            }

            return list.ToArray();
        }

        static Transform Find(Transform root, string name)
        {
            if (root.name == name) return root;
            foreach (Transform child in root)
            {
                Transform found = Find(child, name);
                if (found != null) return found;
            }

            return null;
        }

        static Bounds BoundsOf(GameObject lod)
        {
            MeshRenderer[] rs = lod.GetComponentsInChildren<MeshRenderer>(true);
            var b = new Bounds(lod.transform.position, Vector3.zero);
            for (int i = 0; i < rs.Length; i++)
                if (i == 0) b = rs[i].bounds;
                else b.Encapsulate(rs[i].bounds);
            return b;
        }

        // The model at a world pose under parent, scale 1 in the world: its file and its LOD files, each with its
        // hierarchy, every slot on its batch 04 material. lods: the copies of LOD0, LOD1, LOD2 (the files metrics.json lists).
        public static GameObject Instantiate(string name, Transform parent, Vector3 position, Quaternion rotation, List<string> problems, out List<GameObject> lods)
        {
            lods = new List<GameObject>();
            var files = new List<string> { name };
            files.AddRange(Lods(name));
            var model = new GameObject(name);
            model.transform.SetParent(parent, false);
            model.transform.SetPositionAndRotation(position, rotation);
            Vector3 s = parent != null ? parent.lossyScale : Vector3.one;
            model.transform.localScale = new Vector3(1f / s.x, 1f / s.y, 1f / s.z);
            if ((model.transform.lossyScale - Vector3.one).magnitude > 1e-4f) problems.Add($"Security art: {name} under {parent.name} is not at scale 1");
            foreach (string file in files)
            {
                GameObject asset = Asset(file);
                if (asset == null) { problems.Add($"Security art: no model {file} under {Folder}"); continue; }
                var copy = (GameObject)Object.Instantiate(asset);
                copy.name = file;
                copy.transform.SetParent(model.transform, false);
                copy.transform.localPosition = Vector3.zero;
                copy.transform.localRotation = Quaternion.identity;
                copy.transform.localScale = Vector3.one;
                foreach (MeshRenderer r in copy.GetComponentsInChildren<MeshRenderer>(true))
                {
                    Material[] slots = r.sharedMaterials;
                    var materials = new Material[slots.Length];
                    for (int i = 0; i < slots.Length; i++) materials[i] = MaterialLibrary.SecuritySlot(GearPass.SlotName(slots[i]), problems);
                    r.sharedMaterials = materials;
                    r.receiveGI = ReceiveGI.LightProbes;
                    r.lightProbeUsage = LightProbeUsage.BlendProbes;
                }

                lods.Add(copy);
            }

            if (lods.Count == 0)
            {
                Object.DestroyImmediate(model);
                return null;
            }

            return model;
        }

        static Dictionary<string, object> models;

        static Dictionary<string, object> Model(string name)
        {
            if (models == null)
            {
                var root = (Dictionary<string, object>)DoorRefit.Json.Parse(File.ReadAllText(MetricsPath));
                models = (Dictionary<string, object>)root["models"];
            }

            return models.TryGetValue(name, out object m) ? (Dictionary<string, object>)m : new Dictionary<string, object>();
        }

        // The LOD files metrics.json lists for a model.
        public static List<string> Lods(string name)
        {
            var files = new List<string>();
            if (Model(name).TryGetValue("lods", out object lods) && lods is List<object> list)
                foreach (object o in list) files.Add(Path.GetFileNameWithoutExtension((string)((Dictionary<string, object>)o)["fbx"]));
            return files;
        }

        public static float Size(string name)
        {
            if (!Model(name).TryGetValue("size_unity", out object s)) return 0f;
            float max = 0f;
            foreach (object v in (List<object>)s) max = Mathf.Max(max, (float)(double)v);
            return max;
        }

        // ART_BIBLE 7 (GearPass.LodHeights): LOD0, LOD1, LOD2 from their files; one LOD for a model without LOD files. A
        // part moved out of its file's copy (a camera head) is found under root by its LOD's name.
        static void Lods(string name, Transform root, List<GameObject> lods, PartNames names)
        {
            var levels = new List<LOD>();
            for (int k = 0; k < lods.Count; k++)
            {
                var renderers = new List<Renderer>(lods[k].GetComponentsInChildren<MeshRenderer>(true));
                if (names.head != null)
                {
                    Transform head = Find(root, Lod(names.head, lods[k]));
                    if (head != null)
                        foreach (MeshRenderer r in head.GetComponentsInChildren<MeshRenderer>(true))
                            if (!renderers.Contains(r)) renderers.Add(r);
                }

                if (names.magnet != null)
                    foreach (MeshRenderer r in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include))
                        if (r.name == Lod(names.magnet, lods[k]) && !renderers.Contains(r)) renderers.Add(r);

                float height = lods.Count == 1
                    ? (Size(name) < 0.3f ? GearPass.SmallCull : GearPass.LodHeights[GearPass.LodHeights.Length - 1])
                    : GearPass.LodHeights[Mathf.Min(k, GearPass.LodHeights.Length - 1)];
                levels.Add(new LOD(height, renderers.ToArray()));
            }

            LODGroup group = root.gameObject.AddComponent<LODGroup>();
            group.SetLODs(levels.ToArray());
            group.RecalculateBounds();
        }

        static GameObject Asset(string name)
        {
            foreach (string guid in AssetDatabase.FindAssets(name + " t:Model", new[] { Folder }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                if (Path.GetFileNameWithoutExtension(path) == name) return AssetDatabase.LoadAssetAtPath<GameObject>(path);
            }

            return null;
        }

        public static GameObject Load(string name) => Asset(name);

        // The imported hierarchies, for the import note: Builds/b04/dump.txt.
        public static void Dump()
        {
            AssetDatabase.Refresh();
            var lines = new List<string>();
            foreach (string guid in AssetDatabase.FindAssets("t:Model", new[] { Folder }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                var go = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                lines.Add("== " + path);
                Walk(go.transform, "", lines);
            }

            Directory.CreateDirectory("Builds/b04");
            File.WriteAllLines("Builds/b04/dump.txt", lines);
        }

        static void Walk(Transform t, string indent, List<string> lines)
        {
            var r = t.GetComponent<MeshRenderer>();
            string mats = "";
            if (r != null) foreach (Material m in r.sharedMaterials) mats += (m != null ? m.name : "null") + ",";
            lines.Add($"{indent}{t.name} p{t.localPosition.ToString("F4")} r{t.localRotation.eulerAngles.ToString("F1")} {(r != null ? "mesh[" + mats + "]" : "")}");
            foreach (Transform c in t) Walk(c, indent + "  ", lines);
        }
    }
}