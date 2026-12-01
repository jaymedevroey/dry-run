using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEditor;
using UnityEngine;

namespace DryRun.EditorTools
{
    // M6-L1 interior fix round: the door kits (Batch02) and the security devices (Batch02, Batch04) on L1's gameplay
    // objects. The door kit's placement is the one the old level's refit measured (DoorRefit: Art/Export/
    // level_door_refit.json): every model's local position and yaw on a door root or its pivot, for a 1.1 m kit opening in
    // a 0.2 m wall, the leaf along +x from the hinge and opening towards -z. L1 hangs its doors the same way
    // (L1Builder.Hang), so each L1 door takes the measured locals of the models its JSON row names: leaf, frame and
    // ironmongery by type, readers, signs, maglock and contact by its devices. A door hung along -x (L1's other hand)
    // takes the same set mirrored. Devices away from a door (keypad, glass-break, window contacts, bell box, cameras)
    // stand on their gameplay box, turned to face out of the wall they are fixed to. Every grey-box box they replace
    // loses its renderer and keeps its collider.
    public static partial class L1ArtImport
    {
        public const string DoorBatch = "Batch02_Doors", DeviceBatch = "Batch04_SecurityFittings";

        static readonly string[] DoorKitModels =
        {
            "SM_Door_Leaf_Veneer_A", "SM_Door_Leaf_Steel_A", "SM_Door_Leaf_Security_A", "SM_Door_Frame_Timber_A", "SM_Door_Frame_Steel_A",
            "SM_Door_Frame_Security_A", "SM_Door_Iron_Card_A", "SM_Door_Iron_Push_A", "SM_Door_Iron_Exit_A", "SM_Door_Iron_Secure_A",
            "SM_Door_Reader_A", "SM_Door_Reader_B", "SM_Door_Maglock_A", "SM_Door_Contact_A", "SM_Device_BreakGlass_A",
            "SM_Device_Keypad_Alarm_A", "SM_Door_Sign_FireDoor_A", "SM_Door_Sign_Private_A", "SM_Door_Sign_Secure_A",
            "SM_Door_Sign_StaffOnly_A", "SM_Door_Sign_Workshop_A",
        };

        public const float FrameLift = 0.004f;

        static readonly string[] DeviceModels = { "SM_Sec_Camera_A", "SM_Sec_GlassBreak_A", "SM_Sec_Contact_Window_A", "SM_Sec_BellBox_A", "SM_Sec_Contact_HeavyDuty_A" };

        // Added to ReferencedModels: the kits are copied like any reused model.
        static void KitModels(Dictionary<string, HashSet<string>> refs)
        {
            foreach (var (batch, models) in new[] { (DoorBatch, DoorKitModels), (DeviceBatch, DeviceModels) })
            {
                if (!refs.TryGetValue(batch, out var set)) refs[batch] = set = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach (string m in models) set.Add(m + ".fbx");
            }
        }

        static DoorRefit.Instance Template(string model, Func<DoorRefit.Instance, bool> where = null)
        {
            foreach (DoorRefit.Entry e in DoorRefit.Doors)
                foreach (DoorRefit.Instance i in e.instances)
                    if (i.model == model && (where == null || where(i))) return i;
            return null;
        }

        static GameObject KitModel(string batch, string model, Transform parent, List<string> problems)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{ArtFolder}/{batch}/{model}.fbx");
            if (prefab == null) { problems.Add($"Door and device art: no model {ArtFolder}/{batch}/{model}.fbx"); return null; }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            go.name = model;
            return go;
        }

        static void Dressed(GameObject go, List<L1ArtLighting.Swap> swaps, List<string> problems, List<string> report)
        {
            Dress(go, 0, swaps, new SortedSet<string>(), problems, report, 1f, true);
            dressIndoor = false;
            foreach (Transform t in go.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0);
            attached.Add(go);
        }

        static void DoorsAndDevices(Transform level, List<Renderer> hidden, List<L1ArtLighting.Swap> swaps, List<string> report, List<string> problems)
        {
            L1Json json = L1Json.Parse(File.ReadAllText(L1Layout.SourcePath));
            var dressedDoors = new List<string>();
            var sensors = level.GetComponentsInChildren<Sensor>(true).ToList();
            foreach (L1Json f in json["jeweller"]["floors"].Items)
            foreach (L1Json d in f["doors"].Items)
            {
                string name = d["name"].S;
                Transform holder = level.Find("Doors/" + name);
                Door door = holder != null ? holder.GetComponent<Door>() : null;
                if (door == null) { problems.Add($"Door art: no gameplay door {name}"); continue; }
                bool hasLeafArt = attached.Any(a => a != null && a.transform.IsChildOf(door.pivot));
                float hand = door.leaf.transform.localPosition.x < 0f ? -1f : 1f;
                Transform Side(Transform parent)
                {
                    var t = new GameObject(hand < 0f ? "Kit (mirrored)" : "Kit").transform;
                    t.SetParent(parent, false);
                    t.localScale = new Vector3(hand, 1f, 1f);
                    return t;
                }

                Transform onRoot = null, onPivot = null;
                void Put(DoorRefit.Instance at, string batch)
                {
                    if (at == null) return;
                    Transform parent = at.onPivot ? onPivot ??= Side(door.pivot) : onRoot ??= Side(holder);
                    GameObject go = KitModel(batch, at.model, parent, problems);
                    if (go == null) return;
                    // M6 L1 render pass: the frames' flush threshold lay in the floor's plane and flashed through it with TAA's
                    // jitter (Jayme: the stair door "flickers very brightly"; the flicker map: 30 % of its pixels); a frame
                    // stands FrameLift proud of the floor, as a fitted threshold plate does. The kit's source still has it
                    // flush (Batch02, SM_Door_Frame_*): its owner moves it up there.
                    go.transform.localPosition = at.local + (at.model.StartsWith("SM_Door_Frame_", StringComparison.Ordinal) ? Vector3.up * FrameLift : Vector3.zero);
                    go.transform.localRotation = Quaternion.Euler(0f, at.localYaw, 0f);
                    // A sign on a mirrored kit keeps its place and its face, but its lettering reads the right way round
                    // (walk 01-12: SECURE AREA read backwards): the plate is symmetric, so flipping it back about its own
                    // centre undoes only the mirror of its text.
                    if (hand < 0f && at.model.StartsWith("SM_Door_Sign", StringComparison.Ordinal)) go.transform.localScale = new Vector3(-1f, 1f, 1f);
                    Dressed(go, swaps, problems, report);
                }

                string devices = d.Get("devices").Str("");
                var put = new List<string>();
                if (!hasLeafArt)
                {
                    HideRenderers(door.pivot, hidden);
                    foreach (string kind in new[] { "Leaf_" + d["leaf"].S, "Frame_" + d["frame"].S, "Iron_" + d["ironmongery"].S })
                    {
                        string model = "SM_Door_" + kind + "_A";
                        if (!DoorKitModels.Contains(model)) { problems.Add($"Door art: {name}: no kit model {model} (JSON {kind})"); continue; }
                        Put(Template(model), DoorBatch);
                        put.Add(model);
                    }

                    // Signs on the face of the room the JSON names ("STAFF ONLY on the showroom face"), or both faces.
                    string into = d["opens_into"].S;
                    foreach (var (word, model) in new[] { ("STAFF ONLY", "SM_Door_Sign_StaffOnly_A"), ("PRIVATE", "SM_Door_Sign_Private_A"), ("WORKSHOP", "SM_Door_Sign_Workshop_A"),
                                                         ("SECURE", "SM_Door_Sign_Secure_A"), ("fire-door sign", "SM_Door_Sign_FireDoor_A") })
                    {
                        if (devices.IndexOf(word, StringComparison.OrdinalIgnoreCase) < 0) continue;
                        bool both = devices.IndexOf("both faces", StringComparison.OrdinalIgnoreCase) >= 0 && word == "fire-door sign";
                        // "on the <room> face" of this sign's own clause (the devices are listed in clauses split by ';'):
                        // the strong room's "break-glass on the strong room side" in a later clause put its SECURE AREA
                        // sign on the strong room's face, where the player never sees it.
                        int at0 = devices.IndexOf(word, StringComparison.OrdinalIgnoreCase);
                        int end = devices.IndexOf(';', at0);
                        string clause = end < 0 ? devices.Substring(at0) : devices.Substring(at0, end - at0);
                        int on = clause.IndexOf(" on the ", StringComparison.Ordinal);
                        string faceRoom = on > 0 ? clause.Substring(on + 8).Split(' ')[0] : null;
                        bool approachSide = faceRoom == null || into.IndexOf(faceRoom, StringComparison.OrdinalIgnoreCase) >= 0;   // the -z face
                        foreach (bool minusZ in both ? new[] { true, false } : new[] { approachSide })
                            Put(Template(model, i => (i.local.z < 0f) == minusZ) ?? Mirror(Template(model), minusZ), DoorBatch);
                        put.Add(model);
                    }
                }

                if (devices.Contains("Reader A")) { foreach (var r in Templates("SM_Door_Reader_A")) Put(r, DoorBatch); put.Add("Reader A x2"); }
                if (devices.Contains("Reader B")) { foreach (var r in Templates("SM_Door_Reader_B")) Put(r, DoorBatch); put.Add("Reader B x2"); }
                Maglock maglock = holder.GetComponent<Maglock>();
                if (maglock != null)
                {
                    Put(Template("SM_Door_Maglock_A"), DoorBatch);
                    Transform magnet = holder.Find(IntelPlacement.MagnetName);
                    if (magnet != null) HideRenderers(magnet, hidden);
                    put.Add("maglock");
                }

                Sensor contact = sensors.FirstOrDefault(s => s.door == door && (s.kind == SensorKind.Contact || s.kind == SensorKind.ForcedDoor));
                if (contact != null)
                {
                    Put(Template("SM_Door_Contact_A"), DoorBatch);
                    HideRenderers(contact.transform, hidden);
                    put.Add("contact");
                }

                BreakGlass glass = maglock != null ? level.GetComponentsInChildren<BreakGlass>(true).FirstOrDefault(b => b.maglock == maglock) : null;
                if (glass != null)
                {
                    DoorRefit.Instance at = Template("SM_Device_BreakGlass_A");
                    Put(at, DoorBatch);
                    HideRenderers(glass.transform, hidden);
                    if (at != null)
                    {
                        Vector3 art = holder.TransformPoint(Vector3.Scale(at.local, new Vector3(hand, 1f, 1f)));
                        put.Add($"break-glass ({(art - glass.GetComponent<Collider>().bounds.center).magnitude * 1000f:0} mm from its gameplay box)");
                    }
                }

                dressedDoors.Add($"{name}: {(hasLeafArt ? "leaf art from the shell; " : "")}{string.Join(", ", put)}");
            }

            report.Add($"door art: {string.Join("; ", dressedDoors)}");

            // Devices away from a door: on their box, facing out of their wall.
            var devicesPlaced = new List<string>();
            void OnBox(Transform box, string batch, string model)
            {
                Collider c = box.GetComponent<Collider>();
                Vector3 at = c != null ? c.bounds.center : box.position;
                Vector3 n = WallNormal(at, box);
                GameObject go = KitModel(batch, model, box, problems);
                if (go == null) return;
                go.transform.SetPositionAndRotation(at, Quaternion.Euler(0f, Mathf.Atan2(n.x, n.z) * Mathf.Rad2Deg, 0f));
                Dressed(go, swaps, problems, report);
                HideRenderers(box, hidden, go);
                devicesPlaced.Add($"{model} on {box.name}");
            }

            foreach (Keypad k in level.GetComponentsInChildren<Keypad>(true)) OnBox(k.transform, DoorBatch, "SM_Device_Keypad_Alarm_A");
            foreach (Sensor s in sensors)
            {
                if (s.kind == SensorKind.GlassBreak) OnBox(s.transform, DeviceBatch, "SM_Sec_GlassBreak_A");
                else if (s.kind == SensorKind.Contact && s.door != null && s.door.GetComponentInParent<TraversalLink>() != null) OnBox(s.transform, DeviceBatch, "SM_Sec_Contact_Window_A");
                // The seismic detector now sits on the safe's west side (proof package): the kit has no seismic model, so
                // the heavy-duty surface contact (a small cast box with conduit) stands in, fixed to the safe's side.
                else if (s.kind == SensorKind.Seismic) OnBox(s.transform, DeviceBatch, "SM_Sec_Contact_HeavyDuty_A");
            }

            Transform bell = level.Find("Security/Alarm/Bell Box");
            if (bell != null) OnBox(bell, DeviceBatch, "SM_Sec_BellBox_A");

            foreach (SecurityCamera camera in level.GetComponentsInChildren<SecurityCamera>(true)) CameraArt(camera, hidden, swaps, devicesPlaced, report, problems);
            report.Add($"device art: {string.Join(", ", devicesPlaced)}");
        }

        static IEnumerable<DoorRefit.Instance> Templates(string model)
        {
            foreach (DoorRefit.Entry e in DoorRefit.Doors)
            {
                List<DoorRefit.Instance> list = e.instances.Where(i => i.model == model).ToList();
                if (list.Count > 0) return list;
            }

            return Enumerable.Empty<DoorRefit.Instance>();
        }

        static DoorRefit.Instance Mirror(DoorRefit.Instance i, bool minusZ)
        {
            if (i == null) return null;
            bool isMinus = i.local.z < 0f;
            if (isMinus == minusZ) return i;
            return new DoorRefit.Instance { model = i.model, onPivot = i.onPivot, local = new Vector3(i.local.x, i.local.y, -i.local.z), localYaw = i.localYaw + 180f };
        }

        static void HideRenderers(Transform t, List<Renderer> hidden, GameObject keep)
        {
            foreach (Renderer r in t.GetComponentsInChildren<Renderer>(true))
                if (!r.transform.IsChildOf(keep.transform) && r.enabled && !hidden.Contains(r)) { r.enabled = false; hidden.Add(r); }
        }

        // The face a wall device is fixed to: the nearest wall within 0.4 m of its box, its normal into the room.
        static Vector3 WallNormal(Vector3 at, Transform self)
        {
            Physics.SyncTransforms();
            float best = float.MaxValue;
            Vector3 n = Vector3.forward;
            foreach (Vector3 dir in new[] { Vector3.forward, Vector3.back, Vector3.right, Vector3.left })
                foreach (RaycastHit hit in Physics.RaycastAll(at, dir, 0.4f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore))
                {
                    if (hit.collider.transform.IsChildOf(self) || hit.distance >= best || Mathf.Abs(hit.normal.y) > 0.5f) continue;
                    best = hit.distance;
                    n = new Vector3(hit.normal.x, 0f, hit.normal.z).normalized;
                }

            return n;
        }

        // A camera: the model on the camera's bracket point, its head part under the game's Head so the sweep turns it
        // (SecurityArtPass's rule for the old level); the grey-box plate, stem and housing lose their renderers.
        static void CameraArt(SecurityCamera camera, List<Renderer> hidden, List<L1ArtLighting.Swap> swaps, List<string> placedList, List<string> report, List<string> problems)
        {
            Transform head = camera.head;
            if (head == null) return;
            Vector3 n = WallNormal(camera.transform.position + Vector3.up * 0.27f, camera.transform);
            GameObject go = KitModel(DeviceBatch, "SM_Sec_Camera_A", camera.transform, problems);
            if (go == null) return;
            go.transform.SetPositionAndRotation(camera.transform.position, Quaternion.Euler(0f, Mathf.Atan2(n.x, n.z) * Mathf.Rad2Deg, 0f));
            Dressed(go, swaps, problems, report);
            Transform part = go.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name.StartsWith("Camera_Head", StringComparison.Ordinal));
            if (part == null) problems.Add("Camera art: SM_Sec_Camera_A has no Camera_Head part");
            else
            {
                Quaternion rest = head.localRotation;
                head.localRotation = Quaternion.identity;
                Matrix4x4 rel = go.transform.worldToLocalMatrix * part.localToWorldMatrix;
                part.SetParent(head, false);
                part.localPosition = rel.GetColumn(3);
                part.localRotation = rel.rotation;
                head.localRotation = rest;
                attached.Add(part.gameObject);
            }

            foreach (string path in new[] { "Plate", "Stem", "Head/Housing" })
            {
                Transform t = camera.transform.Find(path);
                Renderer r = t != null ? t.GetComponent<Renderer>() : null;
                if (r != null && r.enabled && !hidden.Contains(r)) { r.enabled = false; hidden.Add(r); }
            }

            // No camera body in a wall or a ceiling: the model's renderers (the swept head included) against the level's
            // solid colliders, 1 cm in from the surface.
            Physics.SyncTransforms();
            var into = new SortedSet<string>();
            foreach (Renderer r in go.GetComponentsInChildren<Renderer>(true).Concat(part != null ? part.GetComponentsInChildren<Renderer>(true) : new Renderer[0]))
            {
                Bounds b = r.bounds;
                foreach (Collider c in Physics.OverlapBox(b.center, Vector3.Max(b.extents - Vector3.one * 0.01f, Vector3.one * 0.001f), Quaternion.identity, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore))
                    if (!c.transform.IsChildOf(camera.transform)) into.Add(c.name);
            }

            if (into.Count > 0) problems.Add($"Camera art on {camera.name}: the model's bounds reach into {string.Join(", ", into)}");
            Vector3 p = camera.transform.position;
            placedList.Add(FormattableString.Invariant($"SM_Sec_Camera_A on {camera.name} at ({p.x:0.00}, {p.y:0.00}, {p.z:0.00}), facing ({n.x:0.0}, {n.z:0.0})"));
        }
    }
}
