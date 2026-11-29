using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using DryRun.Gear;
using DryRun.Heist;
using UnityEditor;
using UnityEngine;

namespace DryRun.EditorTools
{
    // Batch 11, the player's first-person arms (TDD 8e.14), into the gear kit: SK_Player_Arms_A on its material, with the
    // per-tool clips and data of Art/Export/Batch11_FirstPersonArms/metrics.json, as Generated/Gear/SK_Player_Arms_A.prefab
    // (not committed). Called by GearPass.Kit.
    //   Frame: the model is imported without a baked axis conversion. Every action's sockets are sampled and fitted to the
    //          positions metrics.json gives in camera space (the best of the 24 axis rotations plus a translation); the
    //          fit goes on the prefab's Base, and a residual over 2 mm is a build problem (a broken export).
    //   Rest:  where each tool rests is the art's output (integrator's ruling of 29-11-2026: round 3 authors the body
    //          first and the tool follows the hand): poses.<Tool>_Rest.rest_transform_unity_cam, read at import.
    //   Work:  the work clip places the tool (the socket at the grip, +Z dir, +Y up); poses.<Tool>_Work.stance is the
    //          camera the clip was solved from. Until the export carries a value, ArmsStandIn.json (integrator's data,
    //          only below its round) stands in for it.
    //   Framing: poses.<Tool>_Rest.out_of_frame_when_level (a low carry out of the view when looking level).
    //   Limits: every joint_check row against its own bounds and against any joint_limits entry that names its joint, and
    //          the wrists of poses.*.hands against joint_limits.wrist: reported for round 1, build problems from round 2
    //          (JointProblems, tested by ArmsJointLimitTests).
    public static class ArmsPass
    {
        public const string MetricsPath = "Art/Export/Batch11_FirstPersonArms/metrics.json";
        public const string ModelPath = LevelKit.Root + "/Art/Player/SK_Player_Arms_A.fbx";
        public const string MapPrefix = LevelKit.Root + "/Art/Player/T_Player_Arms_A_";
        public const string PrefabPath = GearPass.KitFolder + "/SK_Player_Arms_A.prefab";
        public const string MaterialPath = GearPass.KitFolder + "/M_Player_Arms_A.mat";
        public const float MaxFitMm = 2f;

        static readonly (ToolId tool, string prefix, string model)[] ToolNames =
        {
            (ToolId.LockPick, "LockPick", "SM_Tool_LockPick_Set"), (ToolId.Crowbar, "Crowbar", "SM_Tool_Crowbar_A"),
            (ToolId.Drill, "Drill", "SM_Tool_Drill_Mag_A"), (ToolId.GlassCutter, "Cutter", "SM_Tool_GlassCutter_A"),
        };

        public const string StandInPath = LevelKit.Root + "/Editor/ArmsStandIn.json";

        // Wrist limits (review change 4) while metrics.json carries no joint_limits.
        const float FlexionLimit = 75f, ExtensionLimit = 65f, DeviationLimit = 35f, RadialLimit = 25f;

        public static GameObject Build(List<string> problems, List<string> report)
        {
            report.Add("");
            report.Add("Arms pass (batch 11 first-person arms, TDD 8e.14)");
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
            if (asset == null || !File.Exists(MetricsPath)) { problems.Add($"Arms pass: no {ModelPath} or {MetricsPath}"); return null; }
            var metrics = (Dictionary<string, object>)DoorRefit.Json.Parse(File.ReadAllText(MetricsPath));
            int round = metrics.TryGetValue("round", out object r) ? (int)(double)r : 0;
            var poses = (Dictionary<string, object>)metrics["poses"];
            StandIn(round, poses, report);
            Dictionary<string, AnimationClip> clips = AssetDatabase.LoadAllAssetsAtPath(ModelPath).OfType<AnimationClip>()
                .Where(c => !c.name.StartsWith("__preview__", StringComparison.Ordinal)).ToDictionary(c => c.name);
            report.Add($"round {round}; {clips.Count} clips: {string.Join(", ", clips.Keys.OrderBy(k => k))}");

            var root = new GameObject("SK_Player_Arms_A");
            var holder = new GameObject("Base").transform;
            holder.SetParent(root.transform, false);
            var model = (GameObject)PrefabUtility.InstantiatePrefab(asset);
            model.transform.SetParent(holder, false);
            try
            {
                var rig = root.AddComponent<ArmsRig>();
                rig.round = round;
                rig.model = model.GetComponent<Animator>();
                if (rig.model == null) { problems.Add("Arms pass: the model has no Animator (not imported as Generic)"); return null; }
                rig.model.applyRootMotion = false;
                rig.model.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                rig.model.runtimeAnimatorController = null;
                if (clips.TryGetValue("Empty_Rest", out AnimationClip empty) || clips.TryGetValue("Empty", out empty)) rig.empty = empty;

                Fit(rig, model, poses, clips, problems, report);
                Material material = BuildMaterial(problems);
                foreach (SkinnedMeshRenderer smr in model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    smr.sharedMaterials = Enumerable.Repeat(material, smr.sharedMaterials.Length).ToArray();
                    smr.updateWhenOffscreen = true;
                    smr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    smr.receiveShadows = false;
                    smr.quality = SkinQuality.Bone4;
                    report.Add($"{smr.name}: {smr.sharedMesh.triangles.Length / 3} triangles, {smr.bones.Length} bones, {smr.sharedMaterials.Length} slots on {material.name}");
                }

                foreach ((ToolId tool, string prefix, string modelName) in ToolNames)
                    rig.tools.Add(Tool(tool, prefix, modelName, round, metrics, poses, clips, problems, report));
                Limits(round, metrics, problems, report);
                foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
                {
                    t.gameObject.layer = 0;
                    t.gameObject.isStatic = false;
                }

                foreach (Collider c in root.GetComponentsInChildren<Collider>(true)) problems.Add($"Arms pass: collider {c.name} on the arms");
                if (ArmsRig.Find(root.transform, ArmsRig.RightSocket) == null || ArmsRig.Find(root.transform, ArmsRig.LeftSocket) == null)
                    problems.Add("Arms pass: a grip socket bone is missing");
                if (!rig.Complete) problems.Add("Arms pass: a tool has no rest or work clip; the held view will show it without hands");
                GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
                if (prefab == null) problems.Add($"Arms pass: could not save {PrefabPath}");
                else report.Add($"prefab {PrefabPath}");
                return prefab;
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(root);
            }
        }

        // The model frame: sample every action, fit its sockets to metrics.json's camera-space positions.
        static void Fit(ArmsRig rig, GameObject model, Dictionary<string, object> poses, Dictionary<string, AnimationClip> clips, List<string> problems, List<string> report)
        {
            Transform holder = model.transform.parent;
            var from = new List<Vector3>();
            var to = new List<Vector3>();
            foreach (KeyValuePair<string, object> pose in poses)
            {
                if (!clips.TryGetValue(pose.Key, out AnimationClip clip)) continue;
                var sockets = Dict(pose.Value, "sockets");
                if (sockets == null) continue;
                clip.SampleAnimation(model, 0f);
                foreach ((string side, string bone) in new[] { ("_R", ArmsRig.RightSocket), ("_L", ArmsRig.LeftSocket) })
                {
                    Transform s = ArmsRig.Find(model.transform, bone);
                    var data = Dict(sockets, side);
                    if (s == null || data == null) continue;
                    from.Add(holder.InverseTransformPoint(s.position));
                    to.Add(V(data["position_unity_cam"]));
                }
            }

            if (from.Count < 3) { problems.Add("Arms pass: fewer than 3 sockets to fit the model's frame"); return; }
            Vector3 cf = Mean(from), ct = Mean(to);
            float best = float.MaxValue;
            Quaternion bestRotation = Quaternion.identity;
            foreach (Quaternion q in AxisRotations())
            {
                float sum = 0f;
                for (int i = 0; i < from.Count; i++) sum += (q * (from[i] - cf) + ct - to[i]).sqrMagnitude;
                if (sum < best) { best = sum; bestRotation = q; }
            }

            holder.localRotation = bestRotation;
            holder.localPosition = ct - bestRotation * cf;
            rig.calibrationMm = Mathf.Sqrt(best / from.Count) * 1000f;
            report.Add(string.Format(CultureInfo.InvariantCulture, "frame: rotation {0}, offset {1:F4}, socket RMS {2:F2} mm over {3} sockets",
                bestRotation.eulerAngles, holder.localPosition, rig.calibrationMm, from.Count));
            if (rig.calibrationMm > MaxFitMm) problems.Add($"Arms pass: the sockets fit metrics.json to {rig.calibrationMm:F1} mm RMS (limit {MaxFitMm} mm): axes, units or bind space changed");
            if (rig.empty != null) rig.empty.SampleAnimation(model, 0f);
        }

        static ArmsTool Tool(ToolId id, string prefix, string modelName, int round, Dictionary<string, object> metrics, Dictionary<string, object> poses,
            Dictionary<string, AnimationClip> clips, List<string> problems, List<string> report)
        {
            var t = new ArmsTool { tool = id };
            t.restAction = prefix + "_Rest";
            t.workAction = prefix + "_Work";
            AnimationClip Clip(string name) => clips.TryGetValue(name, out AnimationClip c) ? c : null;
            t.rest = Clip(t.restAction);
            t.work = Clip(t.workAction);
            t.restIdle = Clip(prefix + "_Rest_Idle");
            t.equip = Clip(prefix + "_Equip");
            t.unequip = Clip(prefix + "_Unequip");
            t.toWork = Clip(prefix + "_RestToWork");
            t.toRest = Clip(prefix + "_WorkToRest");
            t.workLoop = Clip(prefix + "_Work_Loop");
            t.workProgress = Clip(prefix + "_Work_Progress");
            if (t.rest == null) problems.Add($"Arms pass: no rest clip {t.restAction}");
            if (t.work == null) problems.Add($"Arms pass: no work clip {t.workAction}");

            // The transforms the rest clip was solved at, and the ruled ones.
            Dictionary<string, object> solved = Dict(Dict(poses, t.restAction), "rest_transform_unity_cam");
            var items = new List<ArmsItemRest>();
            for (int i = 0; solved != null && solved.ContainsKey($"{modelName}[{i}]"); i++)
            {
                var d = (Dictionary<string, object>)solved[$"{modelName}[{i}]"];
                items.Add(new ArmsItemRest { at = V(d["at"]), dir = V(d["dir"]).normalized, up = V(d["up"]).normalized });
            }

            if (items.Count == 0) { problems.Add($"Arms pass: no rest transform for {modelName} ({t.restAction})"); return t; }
            t.items = items.ToArray();
            var rest = Dict(poses, t.restAction);
            t.restOutOfFrame = rest != null && rest.TryGetValue("out_of_frame_when_level", out object oof) && oof is bool b && b;
            var workSockets = Dict(Dict(poses, t.workAction), "sockets");
            ArmsItemRest Socket(string side)
            {
                var d = Dict(workSockets, side);
                return d == null ? default : new ArmsItemRest { at = V(d["position_unity_cam"]), dir = V(d["forward_unity_cam"]).normalized, up = V(d["up_unity_cam"]).normalized };
            }

            t.workR = Socket("_R");
            t.workL = Socket("_L");
            if (t.workR.dir == Vector3.zero) problems.Add($"Arms pass: no sockets in poses.{t.workAction}");
            var stance = Dict(Dict(poses, t.workAction), "stance");
            if (stance == null) { problems.Add($"Arms pass: no stance for {t.workAction}"); return t; }
            t.stance = Stance(id, stance, report);

            report.Add(string.Format(CultureInfo.InvariantCulture,
                "{0}: rest {1} at {2} (out of frame when level: {3}), work {4}; idle {5}, equip {6}, loop {7}, progress {8}; stance eye {9:F3} off {10:F2} side {11:F2} {12} pitch {13}",
                prefix, t.restAction, t.items[0].at.ToString("F3"), t.restOutOfFrame, t.workAction,
                t.restIdle != null, t.equip != null, t.workLoop != null, t.workProgress != null,
                t.stance.eyeHeight, t.stance.distance, t.stance.side, t.stance.sideRef, t.stance.aim ? "aim" : t.stance.pitch.ToString("F0", CultureInfo.InvariantCulture)));
            return t;
        }

        static float Num(Dictionary<string, object> d, string key, float def) => d.TryGetValue(key, out object v) && v is double x ? (float)x : def;

        // A stance as metrics.json gives it. eye_height_m is over the floor the player stands on; a value under 0.5 m cannot
        // be that (round 2 wrote the eye's absolute height, -0.45 m in the light well, over the 0.95 it was solved at), so it
        // is reported and the stance eye over its own floor is taken from eye_unity and the floor under it in the export's
        // scene, eye_floor_m when given, else the posture's eye (crouched 0.95, standing 1.65). pitch_deg null: aimed at the
        // target.
        static ArmsStance Stance(ToolId id, Dictionary<string, object> d, List<string> report)
        {
            var s = new ArmsStance();
            s.crouched = d.TryGetValue("posture", out object p) && p is string posture && posture == "crouched";
            s.eyeHeight = Num(d, "eye_height_m", s.crouched ? 0.95f : 1.65f);
            if (s.eyeHeight < 0.5f)
            {
                float fixedEye = d.ContainsKey("eye_floor_m") && d.TryGetValue("eye_unity", out object e) && e is List<object> ? V(e).y - Num(d, "eye_floor_m", 0f) : (s.crouched ? 0.95f : 1.65f);
                report.Add(string.Format(CultureInfo.InvariantCulture, "{0} stance: eye_height_m {1:0.###} is not a height over the floor; {2:0.###} is used (round 3: write the eye over the player's floor)", id, s.eyeHeight, fixedEye));
                s.eyeHeight = fixedEye;
            }

            s.distance = Num(d, "distance_m", 0f);
            s.side = Num(d, "side_m", 0f);
            string side = d.TryGetValue("side_ref", out object sr) ? sr as string : null;
            s.sideRef = side == "hinge" ? SideRef.Hinge : side == "capstan" ? SideRef.Capstan : SideRef.None;
            s.aim = !(d.TryGetValue("pitch_deg", out object pd) && pd is double);
            s.pitch = s.aim ? 0f : Num(d, "pitch_deg", 0f);
            return s;
        }

        // The integrator's stand-in values (ArmsStandIn.json) merged into the export's poses while its round is below the
        // file's: each value replaces the export's at the same path. Reported value by value.
        static void StandIn(int round, Dictionary<string, object> poses, List<string> report)
        {
            if (!File.Exists(StandInPath)) return;
            var file = (Dictionary<string, object>)DoorRefit.Json.Parse(File.ReadAllText(StandInPath));
            int below = file.TryGetValue("applies_below_round", out object r) && r is double d ? (int)d : 0;
            if (round >= below) { report.Add($"stand-in {StandInPath}: not applied (export round {round}, file applies below {below}); remove it"); return; }
            void Merge(Dictionary<string, object> into, Dictionary<string, object> from, string path)
            {
                foreach (KeyValuePair<string, object> kv in from)
                {
                    if (kv.Value is Dictionary<string, object> sub && into.TryGetValue(kv.Key, out object o) && o is Dictionary<string, object> target) { Merge(target, sub, path + "." + kv.Key); continue; }
                    into.TryGetValue(kv.Key, out object was);
                    into[kv.Key] = kv.Value;
                    report.Add(string.Format(CultureInfo.InvariantCulture, "stand-in {0}.{1}: {2} (export {3})", path, kv.Key, Show(kv.Value), Show(was)));
                }
            }

            if (Dict(file, "poses") is Dictionary<string, object> standIn) Merge(poses, standIn, "poses");
        }

        static string Show(object o) => o is double x ? x.ToString("0.###", CultureInfo.InvariantCulture) : o == null ? "none" : o.ToString();

        // The joint-limit guard (TDD 8e.14.5). Whatever limits the export publishes are used, not a fixed list:
        //   1. every row of joint_check (action, joint, angle, low, high) inside its own bounds;
        //   2. every row inside each joint_limits entry that names its joint: an entry's path ("wrist.flexion",
        //      "elbow_flexion", "shoulder_flexion", ...) as words, all of them in the row's joint name; a number is the
        //      upper limit (from 0), a pair [low, high] the range. An entry or path with "comfort" in it is a comfort band:
        //      reported, never a problem;
        //   3. the wrists of poses.<Clip>.hands.<S> (wrist_flexion_deg negative = flexion, positive = extension;
        //      wrist_deviation_deg negative = ulnar on the right hand, positive = ulnar on the left, as round 2 writes them
        //      and its joint_check confirms) against joint_limits.wrist (flexion, extension, ulnar, radial; the ruled
        //      75, 65, 35, 25 where the export gives none), and against the joint_check row of the same wrist within 0.2 deg
        //      (else the sign convention changed).
        public static List<string> JointBreaches(Dictionary<string, object> metrics, List<string> notes, out string summary)
        {
            var breaches = new List<string>();
            var limits = new List<(string path, string[] words, float lo, float hi, bool comfort)>();
            void Flatten(object o, string path)
            {
                if (o is Dictionary<string, object> d) { foreach (KeyValuePair<string, object> kv in d) Flatten(kv.Value, path.Length > 0 ? path + "." + kv.Key : kv.Key); return; }
                float lo = 0f, hi;
                if (o is double x) hi = (float)x;
                else if (o is List<object> l && l.Count == 2 && l[0] is double a && l[1] is double b) { lo = (float)a; hi = (float)b; }
                else return;
                string[] words = path.ToLowerInvariant().Split(new[] { '.', '_', ' ' }, StringSplitOptions.RemoveEmptyEntries);
                limits.Add((path, words, lo, hi, words.Contains("comfort")));
            }

            Flatten(Dict(metrics, "joint_limits"), "");

            int rows = 0, matched = 0;
            var check = new Dictionary<string, float>();
            if (Dict(metrics, "joint_check") is Dictionary<string, object> jc)
            {
                if (jc.TryGetValue("passed", out object passed) && passed is bool ok && !ok) breaches.Add("joint_check: the export's own joint check did not pass");
                if (jc.TryGetValue("rows", out object list) && list is List<object> all)
                    foreach (object o in all)
                    {
                        if (!(o is Dictionary<string, object> row) || !row.TryGetValue("action", out object ac) || !row.TryGetValue("joint", out object jn) || !(row.TryGetValue("angle", out object an) && an is double ad)) continue;
                        rows++;
                        string action = ac as string, joint = jn as string;
                        float angle = (float)ad;
                        check[action + "|" + joint] = angle;
                        float low = Num(row, "low", float.MinValue), high = Num(row, "high", float.MaxValue);
                        if (angle < low - 1e-3f || angle > high + 1e-3f)
                            breaches.Add(string.Format(CultureInfo.InvariantCulture, "{0} {1} {2:F1} deg outside its bounds {3:0.#} to {4:0.#}", action, joint, angle, low, high));
                        var name = new HashSet<string>(joint.ToLowerInvariant().Split(new[] { ' ', '_', '(', ')', ',' }, StringSplitOptions.RemoveEmptyEntries));
                        foreach ((string path, string[] words, float lo, float hi, bool comfort) in limits)
                        {
                            if (!words.Where(w => w != "comfort").All(name.Contains)) continue;
                            matched++;
                            if (angle >= lo - 1e-3f && angle <= hi + 1e-3f) continue;
                            string line = string.Format(CultureInfo.InvariantCulture, "{0} {1} {2:F1} deg outside joint_limits.{3} {4:0.#} to {5:0.#}", action, joint, angle, path, lo, hi);
                            if (comfort) notes.Add(line); else breaches.Add(line);
                        }
                    }
            }

            float Limit(string key, float def) => limits.Where(l => l.path == "wrist." + key).Select(l => l.hi).DefaultIfEmpty(def).First();
            float flex = Limit("flexion", FlexionLimit), ext = Limit("extension", ExtensionLimit), ulnar = Limit("ulnar", DeviationLimit), radial = Limit("radial", RadialLimit);
            int hands = 0;
            var poses = Dict(metrics, "poses") ?? new Dictionary<string, object>();
            foreach (KeyValuePair<string, object> pose in poses)
                foreach (KeyValuePair<string, object> hand in Dict(pose.Value, "hands") ?? new Dictionary<string, object>())
                {
                    if (!(hand.Value is Dictionary<string, object> h) || !h.ContainsKey("wrist_flexion_deg")) continue;
                    hands++;
                    bool right = hand.Key.EndsWith("R", StringComparison.Ordinal);
                    float fl = Num(h, "wrist_flexion_deg", 0f), dv = Num(h, "wrist_deviation_deg", 0f);
                    string bone = "Hand_" + (right ? "R" : "L");
                    foreach ((string what, float value, float limit) in new[]
                             {
                                 ("flexion", Mathf.Max(0f, -fl), flex), ("extension", Mathf.Max(0f, fl), ext),
                                 ("ulnar deviation", Mathf.Max(0f, right ? -dv : dv), ulnar), ("radial deviation", Mathf.Max(0f, right ? dv : -dv), radial),
                             })
                    {
                        if (value > limit + 1e-3f)
                            breaches.Add(string.Format(CultureInfo.InvariantCulture, "{0} {1} wrist {2} {3:F1} deg over the limit {4:0.#}", pose.Key, bone, what, value, limit));
                        if (check.TryGetValue($"{pose.Key}|{bone} wrist {what}", out float c) && Mathf.Abs(c - value) > 0.2f)
                            breaches.Add(string.Format(CultureInfo.InvariantCulture, "{0} {1} wrist {2}: hands says {3:F1}, joint_check {4:F1} (sign convention changed)", pose.Key, bone, what, value, c));
                    }
                }

            summary = string.Format(CultureInfo.InvariantCulture,
                "joint limits: {0} published ({1} comfort bands); {2} joint_check rows, {3} row-to-limit matches; wrists of {4} hands (flexion {5:0.#}, extension {6:0.#}, ulnar {7:0.#}, radial {8:0.#}): {9} breaches{10}",
                limits.Count, limits.Count(l => l.comfort), rows, matched, hands, flex, ext, ulnar, radial, breaches.Count, breaches.Count > 0 ? ": " + string.Join("; ", breaches) : "");
            return breaches;
        }

        // The build problems of a metrics.json text for the joint limits: none for round 1 (reported only), every breach
        // from round 2. For ArmsJointLimitTests (a deliberately bad pose must fail).
        public static string[] JointProblems(string metricsJson)
        {
            var metrics = (Dictionary<string, object>)DoorRefit.Json.Parse(metricsJson);
            int round = metrics.TryGetValue("round", out object r) && r is double d ? (int)d : 0;
            List<string> breaches = JointBreaches(metrics, new List<string>(), out string _);
            return round >= 2 ? breaches.Select(b => "Arms pass: joint outside the limits: " + b).ToArray() : new string[0];
        }

        static void Limits(int round, Dictionary<string, object> metrics, List<string> problems, List<string> report)
        {
            var notes = new List<string>();
            List<string> breaches = JointBreaches(metrics, notes, out string summary);
            report.Add(summary);
            foreach (string n in notes) report.Add("comfort band: " + n);
            if (Dict(metrics, "joint_limits") == null) report.Add("no joint_limits in metrics.json: the ruled wrist limits are used");
            if (round >= 2)
                foreach (string b in breaches) problems.Add("Arms pass: joint outside the limits: " + b);
        }

        // URP Lit on the batch's four maps (TDD 8e.14.4): _MS is URP's metallic map (R metallic, A smoothness).
        static Material BuildMaterial(List<string> problems)
        {
            Texture2D Map(string suffix)
            {
                var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(MapPrefix + suffix + ".png");
                if (tex == null) problems.Add($"Arms pass: no map {MapPrefix}{suffix}.png");
                return tex;
            }

            var material = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath);
            if (material == null)
            {
                material = new Material(Shader.Find(MaterialLibrary.LitShader));
                AssetDatabase.CreateAsset(material, MaterialPath);
            }

            material.shader = Shader.Find(MaterialLibrary.LitShader);
            material.name = "M_Player_Arms_A";
            material.SetTexture("_BaseMap", Map("BC"));
            material.SetColor("_BaseColor", Color.white);
            material.SetTexture("_BumpMap", Map("N"));
            material.SetFloat("_BumpScale", 1f);
            material.SetTexture("_MetallicGlossMap", Map("MS"));
            material.SetFloat("_Metallic", 0f);
            material.SetFloat("_Smoothness", 1f);
            material.SetFloat("_SmoothnessTextureChannel", 0f);
            material.SetTexture("_OcclusionMap", Map("AO"));
            material.SetFloat("_OcclusionStrength", 1f);
            material.EnableKeyword("_NORMALMAP");
            material.EnableKeyword("_METALLICSPECGLOSSMAP");
            material.EnableKeyword("_OCCLUSIONMAP");
            material.enableInstancing = false;
            EditorUtility.SetDirty(material);
            return material;
        }

        static IEnumerable<Quaternion> AxisRotations()
        {
            int[][] perms = { new[] { 0, 1, 2 }, new[] { 0, 2, 1 }, new[] { 1, 0, 2 }, new[] { 1, 2, 0 }, new[] { 2, 0, 1 }, new[] { 2, 1, 0 } };
            foreach (int[] p in perms)
                for (int signs = 0; signs < 8; signs++)
                {
                    var m = Matrix4x4.identity;
                    for (int c = 0; c < 3; c++)
                    {
                        var col = Vector4.zero;
                        col[p[c]] = (signs & (1 << c)) != 0 ? -1f : 1f;
                        m.SetColumn(c, col);
                    }

                    if (m.determinant > 0f) yield return m.rotation;
                }
        }

        static Dictionary<string, object> Dict(object o, string key) =>
            o is Dictionary<string, object> d && d.TryGetValue(key, out object v) ? v as Dictionary<string, object> : null;

        static Vector3 V(object o)
        {
            var l = (List<object>)o;
            return new Vector3((float)(double)l[0], (float)(double)l[1], (float)(double)l[2]);
        }

        static Vector3 Mean(List<Vector3> points)
        {
            Vector3 sum = Vector3.zero;
            foreach (Vector3 p in points) sum += p;
            return sum / points.Count;
        }
    }
}
