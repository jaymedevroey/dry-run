using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using DryRun.Level;
using UnityEngine;

namespace DryRun.EditorTools
{
    // The level's door data as the art side measured it (Art/Export/level_door_refit.json, written by
    // Art/Blender/Batch02_Doors/build.py; ART_PIPELINE 5 batch 2 refit, docs/art-review/Batch02_Doors.md rulings).
    // The builder reads the file itself at every build, so the level and the models cannot drift apart: hinge roots,
    // yaw, one-way swing, the light-seal stops, the model placements and every device box come from it. A door missing
    // from the file, or a file that disagrees with the builder's openings, is a build problem.
    //
    // Convention (the file's own): Unity world metres; yaw = the Door root's Quaternion.Euler(0, yaw, 0); door-local
    // x along the closed leaf from the hinge, y up, z through the leaf; the stops lie on the leaf's +z face and the leaf
    // opens towards -z (Door.Open with swingAway off targets +openAngle). Models hang under "Pivot" (they turn with the
    // leaf) or "root" (fixed to the Door root); their local position and yaw are in the Door root's space.
    public static class DoorRefit
    {
        public const string FilePath = "Art/Export/level_door_refit.json";
        public const float Tolerance = 0.0015f;

        public sealed class Instance
        {
            public string model;
            public bool onPivot;
            public Vector3 local;
            public float localYaw;
            public bool hasWorld;
            public Bounds world;          // the art side's world bounds of the model, where the file gives them
            public string builderObject;  // the builder box it replaces, where the file names one
        }

        public sealed class DeviceBox
        {
            public string name;           // the builder path (without the note in brackets) or the emitter's name
            public string model;
            public Bounds world;
        }

        public sealed class Entry
        {
            public string name;
            public float floorY;
            public bool alongX;
            public float line, from, to;
            public Vector3 hingeBuilder, hinge;
            public float yawBuilder, yaw, openAngle;
            public bool swingAway, rehung;
            public string opensInto, stopSide;
            public readonly Dictionary<string, Bounds> stops = new Dictionary<string, Bounds>();
            public readonly List<Instance> instances = new List<Instance>();
            public readonly List<DeviceBox> devices = new List<DeviceBox>();
            public bool hardwareClear;
            public float leafMaxDepthMm;

            public Quaternion Rotation => Quaternion.Euler(0f, yaw, 0f);
            public Vector3 World(Vector3 local) => hinge + Rotation * local;
            public string Path => "Doors/" + name;
        }

        static List<Entry> doors;
        static float hingeOffset;
        static string loadedHash;

        public static float HingeOffset { get { Load(); return hingeOffset; } }

        public static IReadOnlyList<Entry> Doors { get { Load(); return doors; } }

        public static Entry Of(string door)
        {
            foreach (Entry e in Doors)
                if (e.name == door) return e;
            return null;
        }

        // A device box the file gives by its builder path ("Level/Security/Alarm/Keypad", "Doors/Stockroom Door/Maglock")
        // or by its emitter's name ("Keypad LED").
        public static bool Device(string name, out Bounds box)
        {
            foreach (Entry e in Doors)
                foreach (DeviceBox d in e.devices)
                    if (d.name == name || d.name == "Level/" + name)
                    {
                        box = d.world;
                        return true;
                    }

            box = default;
            return false;
        }

        // Re-hangs every builder door the file lists, before anything reads the doors (locks, intel, frames, models):
        // the root to the file's hinge and yaw, the swing one way only. The leaf, its collider and every component stay as
        // BuildDoor made them, so only where the axis is and which way it turns change. Checks the file against the
        // builder: the old hinge (the axis 20 mm from the hinge jamb) and the leaf collider must be the ones it measured.
        public static void Hang(Transform doorGroup, List<string> problems)
        {
            var listed = new HashSet<string>();
            foreach (Entry e in Doors)
            {
                listed.Add(e.name);
                Transform holder = doorGroup.Find(e.name);
                Door door = holder != null ? holder.GetComponent<Door>() : null;
                if (door == null) { problems.Add($"Door refit: no builder door {e.name}"); continue; }
                if ((holder.position - e.hingeBuilder).magnitude > Tolerance ||
                    Quaternion.Angle(holder.rotation, Quaternion.Euler(0f, e.yawBuilder, 0f)) > 0.05f)
                    problems.Add($"Door refit: {e.name} was built at {holder.position:F3} yaw {holder.eulerAngles.y:0}, the file measured " +
                                 $"{e.hingeBuilder:F3} yaw {e.yawBuilder:0}: rerun the refit (ART_PIPELINE 2)");
                Bounds leaf = LeafLocal(door);
                if ((leaf.center - new Vector3(0.53f, 1.04f, 0f)).magnitude > Tolerance || (leaf.size - new Vector3(1.06f, 2.06f, 0.05f)).magnitude > Tolerance)
                    problems.Add($"Door refit: {e.name} leaf {leaf.center:F3} {leaf.size:F3} is not the leaf the file was fitted to");

                holder.SetPositionAndRotation(e.hinge, e.Rotation);
                door.swingAway = e.swingAway;
                door.openAngle = e.openAngle;
                if (e.swingAway) problems.Add($"Door refit: {e.name} has stops and still swings both ways");
            }

            foreach (Door door in doorGroup.GetComponentsInChildren<Door>(true))
                if (door.doorway && !listed.Contains(door.name)) problems.Add($"Door refit: {door.name} is not in {FilePath}");
        }

        static Bounds LeafLocal(Door door)
        {
            Transform leaf = door.leaf.transform;
            Vector3 centre = door.transform.InverseTransformPoint(leaf.position);
            Vector3 size = Quaternion.Inverse(door.transform.rotation) * leaf.rotation * leaf.lossyScale;
            return new Bounds(centre, new Vector3(Mathf.Abs(size.x), Mathf.Abs(size.y), Mathf.Abs(size.z)));
        }

        // ---- Loading ----

        static void Load()
        {
            string text = File.Exists(FilePath) ? File.ReadAllText(FilePath) : null;
            string hash = text != null ? text.Length + ":" + text.GetHashCode() : "none";
            if (doors != null && hash == loadedHash) return;
            loadedHash = hash;
            doors = new List<Entry>();
            if (text == null) throw new FileNotFoundException("Door refit: " + FilePath + " is missing (Git LFS pull? merge of the art branch?)");

            var root = (Dictionary<string, object>)Json.Parse(text);
            hingeOffset = F(root["hinge_root_offset"]);
            foreach (object o in (List<object>)root["doors"])
            {
                var d = (Dictionary<string, object>)o;
                var opening = (Dictionary<string, object>)d["opening"];
                var swing = (Dictionary<string, object>)d["swing"];
                var e = new Entry
                {
                    name = (string)d["name"],
                    floorY = F(opening["storey_floor_y"]),
                    alongX = (string)opening["wall_along"] == "x",
                    line = F(opening["wall_line"]),
                    from = F(opening["from"]),
                    to = F(opening["to"]),
                    hingeBuilder = V3(d["hinge_root_builder"]),
                    yawBuilder = F(d["yaw_builder"]),
                    hinge = V3(d["hinge_root"]),
                    yaw = F(d["yaw"]),
                    rehung = (bool)d["rehung"],
                    openAngle = F(swing["open_angle"]),
                    swingAway = (bool)swing["swing_away"],
                    opensInto = (string)swing["opens_into"],
                    stopSide = (string)swing["stop_side_room"],
                };

                foreach (var pair in (Dictionary<string, object>)d["stops_local"])
                {
                    var b = (Dictionary<string, object>)pair.Value;
                    var bounds = new Bounds();
                    bounds.SetMinMax(V3(b["min"]), V3(b["max"]));
                    e.stops[pair.Key] = bounds;
                }

                var seen = new HashSet<string>();
                foreach (string list in new[] { "models", "devices" })
                {
                    if (!d.TryGetValue(list, out object items) || items == null) continue;
                    foreach (object io in (List<object>)items)
                    {
                        var m = (Dictionary<string, object>)io;
                        Bounds world = default;
                        bool hasWorld = m.ContainsKey("world_min");
                        if (hasWorld) world.SetMinMax(V3(m["world_min"]), V3(m["world_max"]));
                        string builder = m.TryGetValue("builder_object", out object bo) ? bo as string : null;
                        string model = m.TryGetValue("model", out object mo) ? mo as string : null;

                        if (model != null)
                        {
                            var inst = new Instance
                            {
                                model = model,
                                onPivot = (string)m["parent"] == "Pivot",
                                local = V3(m["local_position"]),
                                localYaw = F(m["local_yaw"]),
                                hasWorld = hasWorld,
                                world = world,
                                builderObject = BuilderPath(builder),
                            };
                            string key = string.Format(CultureInfo.InvariantCulture, "{0}|{1}|{2:F4}|{3:F4}|{4:F4}|{5:0.#}",
                                inst.model, inst.onPivot, inst.local.x, inst.local.y, inst.local.z, inst.localYaw);
                            if (seen.Add(key)) e.instances.Add(inst);
                            else if (hasWorld)
                                foreach (Instance other in e.instances)
                                    if (other.model == inst.model && (other.local - inst.local).sqrMagnitude < 1e-8f && !other.hasWorld)
                                    {
                                        other.hasWorld = true;
                                        other.world = world;
                                        other.builderObject = inst.builderObject;
                                    }
                        }

                        string path = BuilderPath(builder);
                        if (hasWorld && path != null) e.devices.Add(new DeviceBox { name = path, model = model, world = world });
                        else if (hasWorld && m.TryGetValue("name", out object n) && n is string emitter && builder != null && builder.StartsWith("LightingPass", StringComparison.Ordinal))
                            e.devices.Add(new DeviceBox { name = emitter, model = null, world = world });
                    }
                }

                var check = (Dictionary<string, object>)d["swing_check"];
                e.hardwareClear = (bool)check["hardware_clear_to_90"];
                e.leafMaxDepthMm = F(check["leaf_max_depth_mm"]);
                doors.Add(e);
            }
        }

        // "Level/Security/Alarm/Keypad (SecurityPass.KeypadCentre box)" -> "Level/Security/Alarm/Keypad". Render-only
        // models ("none: ...") and boxes that are not a level path give null.
        static string BuilderPath(string builder)
        {
            if (string.IsNullOrEmpty(builder) || builder.StartsWith("none", StringComparison.Ordinal)) return null;
            int cut = builder.IndexOf(" (", StringComparison.Ordinal);
            string path = cut >= 0 ? builder.Substring(0, cut) : builder;
            return path.StartsWith("Level/", StringComparison.Ordinal) || path.StartsWith("Doors/", StringComparison.Ordinal) ? path : null;
        }

        static float F(object o) => Convert.ToSingle(o, CultureInfo.InvariantCulture);

        static Vector3 V3(object o)
        {
            var l = (List<object>)o;
            return new Vector3(F(l[0]), F(l[1]), F(l[2]));
        }

        // A small JSON reader (objects, arrays, strings, numbers, true, false, null): enough for the pipeline's files.
        // Internal: GearPass reads batch 08's metrics.json with it.
        internal static class Json
        {
            public static object Parse(string s)
            {
                int i = 0;
                object v = Value(s, ref i);
                Skip(s, ref i);
                if (i != s.Length) throw new FormatException("Door refit: trailing text in " + FilePath + " at " + i);
                return v;
            }

            static void Skip(string s, ref int i)
            {
                while (i < s.Length && char.IsWhiteSpace(s[i])) i++;
            }

            static object Value(string s, ref int i)
            {
                Skip(s, ref i);
                if (i >= s.Length) throw new FormatException("Door refit: unexpected end of " + FilePath);
                char c = s[i];
                if (c == '{')
                {
                    var o = new Dictionary<string, object>();
                    i++;
                    Skip(s, ref i);
                    if (s[i] == '}') { i++; return o; }
                    while (true)
                    {
                        Skip(s, ref i);
                        string key = Str(s, ref i);
                        Skip(s, ref i);
                        Expect(s, ref i, ':');
                        o[key] = Value(s, ref i);
                        Skip(s, ref i);
                        if (s[i] == ',') { i++; continue; }
                        Expect(s, ref i, '}');
                        return o;
                    }
                }

                if (c == '[')
                {
                    var l = new List<object>();
                    i++;
                    Skip(s, ref i);
                    if (s[i] == ']') { i++; return l; }
                    while (true)
                    {
                        l.Add(Value(s, ref i));
                        Skip(s, ref i);
                        if (s[i] == ',') { i++; continue; }
                        Expect(s, ref i, ']');
                        return l;
                    }
                }

                if (c == '"') return Str(s, ref i);
                if (s.Length - i >= 4 && string.CompareOrdinal(s, i, "true", 0, 4) == 0) { i += 4; return true; }
                if (s.Length - i >= 5 && string.CompareOrdinal(s, i, "false", 0, 5) == 0) { i += 5; return false; }
                if (s.Length - i >= 4 && string.CompareOrdinal(s, i, "null", 0, 4) == 0) { i += 4; return null; }
                int start = i;
                while (i < s.Length && "+-0123456789.eE".IndexOf(s[i]) >= 0) i++;
                if (i == start) throw new FormatException("Door refit: unexpected '" + c + "' in " + FilePath + " at " + i);
                return double.Parse(s.Substring(start, i - start), NumberStyles.Float, CultureInfo.InvariantCulture);
            }

            static void Expect(string s, ref int i, char c)
            {
                if (i >= s.Length || s[i] != c) throw new FormatException($"Door refit: expected '{c}' in {FilePath} at {i}");
                i++;
            }

            static string Str(string s, ref int i)
            {
                Expect(s, ref i, '"');
                var b = new StringBuilder();
                while (s[i] != '"')
                {
                    char c = s[i++];
                    if (c != '\\') { b.Append(c); continue; }
                    char e = s[i++];
                    switch (e)
                    {
                        case 'n': b.Append('\n'); break;
                        case 't': b.Append('\t'); break;
                        case 'r': b.Append('\r'); break;
                        case 'b': b.Append('\b'); break;
                        case 'f': b.Append('\f'); break;
                        case 'u': b.Append((char)int.Parse(s.Substring(i, 4), NumberStyles.HexNumber)); i += 4; break;
                        default: b.Append(e); break;
                    }
                }

                i++;
                return b.ToString();
            }
        }
    }
}
